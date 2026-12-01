"""Наблюдение 1: две схемы весов на одном наборе функций.

Набор — все функции группы хотя бы с одним холодным стартом.
Схема «по событиям»: каждое событие весит одинаково, медиана по событиям.
Схема «по функциям»: каждая функция весит одинаково, медиана пофункциональных
медиан.

Запуск из корня репозитория:
    python src/obs1_weights.py [--cold-starts DIR] [--out DIR]
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PERIODS = ['до праздника', 'праздник', 'после праздника']  # дни 0–13, 14–23, 24–30
MONTH = 'весь месяц'
# Числа демо на R5: README.md, docs/demo.md.
DEMO_R5 = {'событий': 805745, 'медиана': 0.447381, 'p95': 4.192305}
BLUE, ORANGE = '#257de0', '#f47230'


def load_cold_starts(path):
    files = sorted(Path(path).glob('*.csv'))
    if not files:
        raise SystemExit(f'Нет холодных стартов R5 в {path}.\n'
                         'Выполните `bash scripts/run_demo.sh`: он скачает и распакует их.\n'
                         'При ручном скачивании архив кладётся в data/raw/R5.zip '
                         '(README.md, раздел «Сокращённый запуск»).')
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    df['funcID'] = (df.funcName.astype(str) + '---' + df.userID.astype(str) + '---'
                    + df.podID.str.split('-').str[:3].str.join('-'))
    return df


def compare_weights(events):
    """events — столбцы funcID, totalCost_cold_start и необязательный period."""
    if 'period' not in events:
        events = events.assign(period=MONTH)
    rows = []
    for period, part in events.groupby('period', sort=False, observed=True):
        per_function = part.groupby('funcID').totalCost_cold_start.median()
        rows.append({'период': period,
                     'событий': len(part),
                     'функций': len(per_function),
                     'медиана по событиям': part.totalCost_cold_start.median(),
                     'медиана по функциям': per_function.median()})
    return pd.DataFrame(rows)


def check_demo(df):
    """Сверка с демо: те же события R5, те же числа."""
    got = {'событий': len(df), 'медиана': round(df.totalCost_cold_start.median(), 6),
           'p95': round(df.totalCost_cold_start.quantile(0.95), 6)}
    for name in DEMO_R5:
        print(f'{name}: ожидалось {DEMO_R5[name]}, получено {got[name]}')
    if got != DEMO_R5:
        raise SystemExit('Числа разошлись с демо.')


def check_hand_example():
    """Обе схемы весов на трёх функциях, результат известен вручную."""
    example = pd.DataFrame({'funcID': ['A'] * 5 + ['B'] * 2 + ['C'],
                            'totalCost_cold_start': [0.1, 0.2, 0.3, 0.4, 10.0, 1.0, 2.0, 3.0]})
    got = compare_weights(example).iloc[0]
    expected = {'медиана по событиям': 0.7, 'медиана по функциям': 1.5}
    for name, value in expected.items():
        print(f'ручной пример, {name}: ожидалось {value}, получено {got[name]}')
    if any(got[name] != value for name, value in expected.items()):
        raise SystemExit('Ручной пример разошёлся.')


def weighted_cdf(values, weights):
    order = values.argsort()
    return values[order], weights[order].cumsum() / weights.sum()


def plot_cdf(df, out):
    """CDF длительности старта за месяц по событиям и по медианам функций."""
    import numpy as np
    function_medians = df.groupby('funcID').totalCost_cold_start.median().to_numpy()
    fig, ax = plt.subplots(figsize=(7, 4))
    # (значения, подпись, цвет, доля для подписи)
    for values, label, color, share in [
        (df.totalCost_cold_start.to_numpy(), 'по событиям', BLUE, 0.3),
        (function_medians, 'по функциям (медианы функций)', ORANGE, 0.75),
    ]:
        x, y = weighted_cdf(values, np.ones(len(values)))
        ax.plot(x, y, color=color, linewidth=2, label=label)
        at_share = x[y.searchsorted(share)]
        ax.annotate(label, (at_share, share), xytext=(8, 0), textcoords='offset points',
                    va='center', ha='right', color='#191919', fontsize=10)
    ax.set_xscale('log')
    ax.set_ylim(0, 1.02)
    ax.set_xlabel('Длительность холодного старта, с')
    ax.set_ylabel('Доля')
    ax.set_title('R5, дни 0–30: CDF при двух схемах весов', loc='left', color='#191919')
    ax.legend(loc='lower right', frameon=False)
    ax.grid(axis='y', color='#e6e6e6', linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)
    for side in ('left', 'bottom'):
        ax.spines[side].set_color('#cccccc')
    ax.tick_params(colors='#666666')
    fig.tight_layout()
    fig.savefig(out / 'cold-start-cdf-two-weightings.png', dpi=150, facecolor='white')
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cold-starts', default=ROOT / 'datasets/cold_start_dataset/cold_start/R5')
    parser.add_argument('--out', default=ROOT / 'results/checkpoint-2/obs1')
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    df = load_cold_starts(args.cold_starts)
    if Path(args.cold_starts).resolve() == Path(parser.get_default('cold_starts')).resolve():
        check_demo(df)
    df['period'] = pd.cut(df.day, [-1, 13, 23, 30], labels=list(PERIODS))
    month = df.assign(period=MONTH)
    table = pd.concat([compare_weights(df), compare_weights(month)], ignore_index=True)
    table.to_csv(out / 'weights.csv', index=False, float_format='%.8f')
    print(table.to_string(index=False))
    check_hand_example()
    plot_cdf(df, out)


if __name__ == '__main__':
    main()
