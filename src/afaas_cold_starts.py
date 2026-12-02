import matplotlib
import numpy as np
import pandas as pd

from load_checkpoint2 import AFAAS, R5, ROOT

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    afaas = pd.read_csv(AFAAS, encoding="utf-8-sig", usecols=["day", "total_cost(ms)"])
    afaas_seconds = afaas["total_cost(ms)"] / 1000
    if (
        len(afaas) != 195917
        or not afaas.day.eq(20250420).all()
        or not np.isclose(afaas_seconds.median(), 0.020495021, rtol=0, atol=1e-12)
    ):
        raise ValueError("Число строк, день или медиана AFaaS расходятся с исходным CSV")
    huawei = pd.concat(
        [pd.read_csv(R5 / f"day_{day:02d}.csv", usecols=["totalCost_cold_start"]) for day in range(31)],
        ignore_index=True,
    )
    traces = {
        "AFaaS": ("20250420", afaas_seconds),
        "Huawei R5": ("0–30", huawei["totalCost_cold_start"]),
    }
    out = ROOT / "results/checkpoint-2/afaas"
    out.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    rows = []
    for name, (days, seconds) in traces.items():
        if not (np.isfinite(seconds) & (seconds > 0)).all():
            raise ValueError(f"{name}: ожидались конечные положительные длительности")
        rows.append((name, days, len(seconds), seconds.median(), seconds.quantile(0.95)))
        ax.ecdf(seconds, label=name)
    summary = pd.DataFrame(rows, columns=["trace", "day", "events", "median_s", "p95_s"])
    summary.to_csv(out / "summary.csv", index=False, float_format="%.9f")
    ax.set(
        xscale="log",
        ylim=(0, 1.01),
        xlabel="Длительность холодного старта, с",
        ylabel="Доля событий ≤ указанной длительности",
    )
    ax.legend(loc="lower right")
    ax.grid(axis="y", alpha=0.25)
    fig.savefig(out / "cold-start-cdf.png", dpi=150)
    plt.close(fig)
    print(summary.to_string(index=False, float_format=lambda x: f"{x:.9f}"))


if __name__ == "__main__":
    main()
