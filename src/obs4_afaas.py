from pathlib import Path

import numpy as np
import pandas as pd

from load_checkpoint2 import AFAAS, ROOT, SOURCES, prepare_source
from obs4_aggregation import MONTH, STEPS, spearman, windows

import matplotlib.pyplot as plt

DAY = pd.Timestamp("2025-04-20")
OUT = ROOT / "results/checkpoint-2/afaas/obs4"
R5_BASELINE = ROOT / "results/checkpoint-2/obs4/rho.csv"


def load_events(path: Path):
    duration_columns = {
        "total_cost(ms)": "total_s",
        "pod_allocation_cost(ms)": "pod_allocation_s",
        "create_instance_cost(ms)": "create_instance_s",
    }
    data = pd.read_csv(path, usecols=["time", "deploy_code_cost", *duration_columns], encoding="utf-8-sig")
    times = pd.to_datetime(data["time"].str.strip(), format="ISO8601")
    if times.isna().any():
        raise ValueError("В трассе AFaaS отсутствует время события")
    on_day = times.ge(DAY) & times.lt(DAY + pd.Timedelta(days=1))
    data = data.loc[on_day]
    metrics = data[list(duration_columns)].rename(columns=duration_columns) / 1000
    deploy = data["deploy_code_cost"].astype("string")
    deploy_ms = pd.to_numeric(deploy.str.removesuffix("µs"))
    metrics["deploy_code_s"] = deploy_ms.where(~deploy.str.endswith("µs"), deploy_ms / 1000) / 1000
    if metrics.empty or not np.isfinite(metrics.to_numpy(dtype=float)).all() or (metrics < 0).any().any():
        raise ValueError("Ожидались события AFaaS с конечными неотрицательными длительностями")
    print(f"AFaaS: {len(data)} из {len(times)} событий за {DAY.date()} по полю time")
    return metrics.assign(time=(times.loc[on_day] - DAY).dt.total_seconds())


def plot_comparison(summary):
    fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")
    steps = summary["step_min"].astype(str)
    ax.axhline(0, color="0.7", linewidth=1)
    ax.plot(steps, summary["afaas_rho"], "o-", color="#b65321", label="AFaaS · 20 апреля 2025")
    ax.plot(steps, summary["r5_rho"], "s--", color="#285d8e", label="Huawei R5 · 31 день")
    ax.set(
        xlabel="Размер окна, мин",
        ylabel="ρ Спирмена",
        ylim=(-1, 1),
        title="Число холодных стартов и их средняя длительность",
    )
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False)
    fig.savefig(OUT / "rho-by-step.png", dpi=160)
    plt.close(fig)


def main():
    AFAAS.parent.mkdir(parents=True, exist_ok=True)
    prepare_source(AFAAS, *SOURCES[AFAAS])
    events = load_events(AFAAS)
    metrics = events.columns.drop("time").tolist()
    r5 = pd.read_csv(R5_BASELINE).set_index(["период", "шаг"])
    rows = []
    matrices = {}
    for label, seconds in STEPS.items():
        aggregates = windows(events, seconds, metrics=metrics)
        rho, p = spearman(aggregates["total_s"], aggregates["num_cold_starts"])
        baseline = r5.loc[(MONTH, label)]
        minutes = seconds // 60
        rows.append(
            (
                minutes,
                int(aggregates["num_cold_starts"].sum()),
                len(aggregates),
                rho,
                p,
                int(baseline["окон"]),
                baseline["rho"],
            )
        )
        matrices[minutes] = aggregates.corr(method="spearman")

    summary = pd.DataFrame(
        rows,
        columns=["step_min", "afaas_events", "afaas_windows", "afaas_rho", "afaas_p_approx", "r5_windows", "r5_rho"],
    )
    OUT.mkdir(parents=True, exist_ok=True)
    summary.to_csv(OUT / "rho.csv", index=False, float_format="%.8g")
    pd.concat(matrices, names=["step_min", "metric"]).to_csv(OUT / "matrices.csv", float_format="%.8g")
    plot_comparison(summary)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
