"""Наблюдение 1: две схемы весов на одном наборе функций.

Набор — все функции группы хотя бы с одним холодным стартом.
«По событиям» — медиана длительностей всех событий группы.
«По функциям» — медиана пофункциональных медиан.

Запуск из корня репозитория:
    python src/obs1_weights.py [--cold-starts DIR] [--out DIR]
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
R5_COLD_STARTS = ROOT / 'datasets/cold_start_dataset/cold_start/R5'
# дни 0–13, 14–23, 24–30
PERIODS = ['до праздника', 'праздник', 'после праздника']
MONTH = 'весь месяц'
# числа демо на R5 из README.md и docs/demo.md
DEMO_R5 = {'событий': 805745, 'медиана': 0.447381, 'p95': 4.192305}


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


def cdf(values):
    values = np.sort(values)
    return values, np.arange(1, len(values) + 1) / len(values)


def plot_cdf(df, out):
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.step(*cdf(df.totalCost_cold_start), where='post', label='по событиям')
    ax.step(*cdf(df.groupby('funcID').totalCost_cold_start.median()), where='post',
            label='по функциям (медианы функций)')
    ax.set_xscale('log')
    ax.set_ylim(0, 1.02)
    ax.set_xlabel('Длительность холодного старта, с')
    ax.set_ylabel('Доля')
    ax.set_title('R5, дни 0–30: CDF при двух схемах весов', loc='left')
    ax.legend(frameon=False)
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / 'cold-start-cdf-two-weightings.png', dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cold-starts', default=R5_COLD_STARTS)
    parser.add_argument('--out', default=ROOT / 'results/checkpoint-2/obs1')
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    df = load_cold_starts(args.cold_starts)
    if Path(args.cold_starts).resolve() == R5_COLD_STARTS.resolve():
        check_demo(df)
    df['period'] = pd.cut(df.day, [-1, 13, 23, 30], labels=PERIODS)
    month = df.assign(period=MONTH)
    table = pd.concat([compare_weights(df), compare_weights(month)], ignore_index=True)
    table.to_csv(out / 'weights.csv', index=False, float_format='%.8f')
    print(table.to_string(index=False))
    check_hand_example()
    plot_cdf(df, out)


if __name__ == '__main__':
    main()
