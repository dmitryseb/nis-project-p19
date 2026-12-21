"""Наблюдение 4: связь числа холодных стартов с их длительностью (рис. 12).

События холодных стартов группируются в окна фиксированного шага. Для каждого
окна — число стартов и средние длительность и компоненты по всем функциям
региона. Между рядами считается ρ Спирмена; окна без стартов не учитываются.

Запуск из корня репозитория:
    python src/obs4_aggregation.py [--region R5] [--cold-starts DIR] [--out DIR]
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from obs1_weights import load_cold_starts

ROOT = Path(__file__).resolve().parent.parent
PERIODS = ['до праздника', 'праздник', 'после праздника']
MONTH = 'весь месяц'
STEPS = {'1 мин': 60, '15 мин': 15 * 60, '1 ч': 60 * 60}
STEP_FILES = {'1 мин': '1min', '15 мин': '15min', '1 ч': '1h'}
COLUMNS = {
    'totalCost_cold_start': 'длительность старта',
    'deployCodeCost': 'доставка кода',
    'deployDependencyCost': 'доставка зависимостей',
    'schedulingCost': 'планирование',
    'podAllocationCost': 'выделение pod',
    'num_cold_starts': 'число стартов',
}
ARTICLE_FIG12 = {
    'R1': {'deployCodeCost': 0.2, 'deployDependencyCost': 0.8, 'schedulingCost': 0.9,
           'podAllocationCost': 0.4, 'num_cold_starts': 0.7},
    'R2': {'deployCodeCost': -0.0, 'deployDependencyCost': 0.1, 'schedulingCost': 0.4,
           'podAllocationCost': 0.9, 'num_cold_starts': 0.2},
    'R3': {'deployCodeCost': 0.6, 'deployDependencyCost': 0.3, 'schedulingCost': 0.8,
           'podAllocationCost': -0.1, 'num_cold_starts': 0.3},
    'R4': {'deployCodeCost': 0.1, 'deployDependencyCost': 0.6, 'schedulingCost': 0.3,
           'podAllocationCost': 0.8, 'num_cold_starts': 0.4},
    'R5': {'deployCodeCost': 0.2, 'deployDependencyCost': 0.8, 'schedulingCost': 0.7,
           'podAllocationCost': 0.6, 'num_cold_starts': -0.1},
}
FIGURE = {'R1': '12a', 'R2': '12b', 'R3': '12c', 'R4': '12d', 'R5': '12e'}
SHORT = ['длит.', 'код', 'зависим.', 'планир.', 'pod', 'число']


def windows(events, step, metrics=None):
    window = (events.time // step).astype('int64')
    grouped = events.groupby(window)
    if metrics is None:
        metrics = [c for c in COLUMNS if c != 'num_cold_starts']
    series = grouped[metrics].mean()
    series['num_cold_starts'] = grouped.size()
    return series


def spearman(x, y):
    result = spearmanr(x, y)
    return result.statistic, result.pvalue


def correlations(events):
    rows = []
    groups = [(MONTH, events)] + list(events.groupby('period', sort=False, observed=True))
    for period, part in groups:
        for step_name, step in STEPS.items():
            series = windows(part, step)
            rho, p = spearman(series.totalCost_cold_start, series.num_cold_starts)
            rows.append({'шаг': step_name, 'период': period, 'окон': len(series),
                         'rho': rho, 'p': p})
    return pd.DataFrame(rows)


def matrix(events, step):
    series = windows(events, step)[list(COLUMNS)]
    return series.corr(method='spearman').rename(index=COLUMNS, columns=COLUMNS)


def plot_matrices(matrices, out, region):
    fig, axes = plt.subplots(1, len(matrices), figsize=(4.2 * len(matrices) + 1, 4.6))
    for ax, (step_name, m) in zip(axes, matrices.items()):
        image = ax.imshow(m.to_numpy(), cmap='coolwarm', vmin=-1, vmax=1)
        for i in range(len(m)):
            for j in range(len(m)):
                ax.text(j, i, f'{m.iat[i, j]:.2f}', ha='center', va='center',
                        fontsize=8)
        ax.set_xticks(range(len(m)), SHORT, rotation=45, ha='right', fontsize=8)
        ax.set_yticks(range(len(m)), list(m.index), fontsize=8)
        ax.set_title(f'шаг {step_name}', loc='left', fontsize=11)
        ax.tick_params(length=0)
        for side in ax.spines.values():
            side.set_visible(False)
        if ax is not axes[0]:
            ax.set_yticklabels([])
    bar = fig.colorbar(image, ax=axes, shrink=0.8, pad=0.02)
    bar.set_label('ρ Спирмена')
    bar.outline.set_visible(False)
    fig.suptitle(f'{region}, дни 0–30: матрицы ρ Спирмена, как на рис. 12', x=0.01, ha='left')
    fig.savefig(out / 'matrices.png', dpi=150, facecolor='white', bbox_inches='tight')
    plt.close(fig)


def plot(table, out, region):
    fig, ax = plt.subplots(figsize=(7, 4))
    x = np.arange(len(STEPS))
    for period, part in table.groupby('период', sort=False):
        ax.plot(x, part.rho, marker='o', linewidth=2, label=period)
    paper = ARTICLE_FIG12[region]['num_cold_starts']
    ax.axhline(paper, color='gray', linestyle='--', linewidth=1)
    ax.annotate(f'статья, {region}, 1 мин: {paper:+.1f}'.replace('.', ','), (x[-1], paper),
                xytext=(0, -12), textcoords='offset points', ha='right', color='gray', fontsize=9)
    ax.axhline(0, color='lightgray', linewidth=0.8)
    ax.set_xticks(x, list(STEPS))
    ax.set_xlabel('Шаг агрегации')
    ax.set_ylabel('ρ Спирмена')
    ax.set_title(f'{region}: ρ(средняя длительность старта, число стартов)', loc='left')
    ax.legend(frameon=False, fontsize=9)
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / 'rho-by-step.png', dpi=150, facecolor='white')
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--region', default='R5', choices=list(ARTICLE_FIG12))
    parser.add_argument('--cold-starts')
    parser.add_argument('--out')
    args = parser.parse_args()
    region = args.region
    cold_starts = args.cold_starts or ROOT / 'datasets/cold_start_dataset/cold_start' / region
    out = Path(args.out or ROOT / 'results/checkpoint-2/obs4' / region)
    out.mkdir(parents=True, exist_ok=True)

    df = load_cold_starts(cold_starts)
    df['period'] = pd.cut(df.day, [-1, 13, 23, 30], labels=list(PERIODS))

    table = correlations(df)
    table.to_csv(out / 'rho.csv', index=False, float_format='%.4f')
    print(table.to_string(index=False))

    matrices = {name: matrix(df, step) for name, step in STEPS.items()}
    for name, m in matrices.items():
        m.to_csv(out / f'matrix-{STEP_FILES[name]}.csv', float_format='%.2f')
    row = matrices['1 мин'].loc['длительность старта']
    print(f'\nρ с длительностью старта, весь месяц, 1 мин: наш расчёт / рис. {FIGURE[region]}')
    for column, paper in ARTICLE_FIG12[region].items():
        print(f'  {COLUMNS[column]}: {row[COLUMNS[column]]:.2f} / {paper}')

    plot(table, out, region)
    plot_matrices(matrices, out, region)


if __name__ == '__main__':
    main()
