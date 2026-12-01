"""Наблюдение 2: Pod Utility Ratio подов R5 за день 30.

Выборка — поды с хотя бы одним запросом в журнале за день 30 и с событием
холодного старта в тот же день; соединение по podID, funcName и userID.
Под без события старта в дне 30 начался раньше, под с последним запросом
в последних KEEP_ALIVE секундах дня мог жить дальше — оба исключаются
из расчёта и учитываются отдельно.

Полезное время = длительность холодного старта + промежуток от первого
до последнего запроса пода (в статье: время жизни пода минус keep-alive).
PUR = полезное время / длительность холодного старта.

Запуск из корня репозитория:
    python src/obs2_pur.py [--requests DIR] [--cold-starts FILE] [--out DIR]

--requests — папка с журналом запросов R5 за день 30 (data/raw/R5-requests).
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DAY = 30
DAY_END = (DAY + 1) * 86400
KEEP_ALIVE = 60  # с
KEY = ['podID', 'funcName', 'userID']
REQUESTS_URL = 'https://drive.google.com/file/d/102AFIHkEQHuvG8-hZeWHVFqXeeI-a8xS/view'
BLUE, GRAY, TEXT, GRID = '#257de0', '#666666', '#191919', '#e6e6e6'


def load_requests(path):
    files = sorted(Path(path).glob('*.csv'))
    if not files:
        raise SystemExit(f'Нет журнала запросов R5 в {path}.\n'
                         f'Архив скачивается вручную: {REQUESTS_URL}\n'
                         'Распакуйте его и положите папку с 200 CSV в data/raw/ '
                         'под именем R5-requests.')
    cols = ['time_worker', 'funcName', 'userID', 'podID']
    return pd.concat(
        [pd.read_csv(f, usecols=cols, dtype={'funcName': str, 'userID': str}) for f in files],
        ignore_index=True)


def load_cold_starts(path):
    df = pd.read_csv(path, dtype={'funcName': str, 'userID': str})
    if df.day.nunique() != 1 or df.day.iloc[0] != DAY:
        raise SystemExit(f'Ожидались события дня {DAY}.')
    return df


def pod_table(requests, cold_starts, day_end=DAY_END, keep_alive=KEEP_ALIVE):
    """Таблица на под: первый и последний запрос, число запросов, старт, PUR."""
    if cold_starts.duplicated(KEY).any():
        raise SystemExit('У пода несколько событий старта с той же функцией.')
    pods = requests.groupby(KEY, sort=False).time_worker.agg(
        first='min', last='max', requests='size').reset_index()
    pods = pods.merge(cold_starts[KEY + ['totalCost_cold_start']], on=KEY, how='left')
    pods['started_before'] = pods.totalCost_cold_start.isna()
    pods['alive_at_end'] = pods['last'] > day_end - keep_alive
    pods['pur'] = 1 + (pods['last'] - pods['first']) / pods.totalCost_cold_start
    pods['funcID'] = (pods.funcName + '---' + pods.userID + '---'
                      + pods.podID.str.split('-').str[:3].str.join('-'))
    return pods


def in_calculation(pods):
    """Поды, по которым считается PUR."""
    return pods[~(pods.started_before | pods.alive_at_end)]


def summarize(pods, requests_total, cold_events):
    """Показатели по выборке: что вошло в расчёт и что получилось."""
    calc = in_calculation(pods)
    pur, single = calc.pur, calc.requests == 1
    fmt = lambda n: f'{int(n):,}'.replace(',', ' ')
    rows = [
        ('запросов в журнале', fmt(requests_total)),
        ('событий старта в дне 30', fmt(cold_events)),
        ('из них соединены с запросами', fmt((~pods.started_before).sum())),
        ('подов в журнале', fmt(len(pods))),
        ('подов без старта в дне 30 (исключены)', fmt(pods.started_before.sum())),
        ('запросов в подах без старта', fmt(pods[pods.started_before].requests.sum())),
        ('подов, живых в конце дня (исключены)', fmt((pods.alive_at_end & ~pods.started_before).sum())),
        ('подов в расчёте', fmt(len(calc))),
        ('подов с одним запросом', f'{fmt(single.sum())} ({single.mean():.1%})'),
        ('медиана PUR', f'{pur.median():.3f}'),
        ('минимум PUR', f'{pur.min():.3f}'),
        ('доля PUR < 10', f'{(pur < 10).mean():.1%}'),
        ('доля PUR > 100', f'{(pur > 100).mean():.1%}'),
    ]
    return pd.DataFrame(rows, columns=['показатель', 'значение'])


def plot_cdf(pods, out):
    pur = np.sort(in_calculation(pods).pur.to_numpy())
    share = np.arange(1, len(pur) + 1) / len(pur)
    median = float(np.median(pur))
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.step(pur, share, where='post', color=BLUE, linewidth=2)
    at = min(np.searchsorted(pur, median), len(pur) - 1)
    ax.plot(pur[at], share[at], 'o', color=BLUE, markersize=8,
            markeredgecolor='white', markeredgewidth=2, zorder=3)
    ax.annotate(f'медиана {median:.2f}', (pur[at], share[at]), xytext=(12, 40),
                textcoords='offset points', color=TEXT, fontsize=10, va='center')
    ax.set_xscale('log')
    ax.set_ylim(0, 1.02)
    ax.set_xlabel('PUR')
    ax.set_ylabel('Доля подов')
    ax.set_title(f'R5, день {DAY}: CDF Pod Utility Ratio, подов в расчёте {len(pur):,}'.replace(',', ' '),
                 loc='left', color=TEXT)
    ax.grid(axis='y', color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)
    for side in ('left', 'bottom'):
        ax.spines[side].set_color('#cccccc')
    ax.tick_params(colors=GRAY)
    fig.tight_layout()
    fig.savefig(out / 'pur-cdf.png', dpi=150, facecolor='white')
    plt.close(fig)


# Под из отчёта: его PUR сверен вручную по строкам журнала и события старта.
EXAMPLE_POD = ('pool22-300-128-0000030271', '388', '155')  # podID, funcName, userID
EXAMPLE_PUR = 4.055197


def check_example_pod(pods):
    row = pods.set_index(KEY).loc[EXAMPLE_POD]
    print(f'пример, под {EXAMPLE_POD[0]}: запросов {row["requests"]}, первый {row["first"]}, '
          f'последний {row["last"]}, длительность старта {row["totalCost_cold_start"]}')
    pur = round(row['pur'], 6)
    print(f'пример, PUR: ожидалось {EXAMPLE_PUR}, получено {pur}')
    if pur != EXAMPLE_PUR:
        raise SystemExit('Пример разошёлся.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--requests', default=ROOT / 'data/raw/R5-requests')
    parser.add_argument('--cold-starts',
                        default=ROOT / 'datasets/cold_start_dataset/cold_start/R5/day_30.csv')
    parser.add_argument('--out', default=ROOT / 'results/checkpoint-2/obs2')
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    requests = load_requests(args.requests)
    cold_starts = load_cold_starts(args.cold_starts)
    pods = pod_table(requests, cold_starts)

    summary = summarize(pods, len(requests), len(cold_starts))
    summary.to_csv(out / 'pur.csv', index=False)
    print(summary.to_string(index=False))
    check_example_pod(pods)
    plot_cdf(pods, out)


if __name__ == '__main__':
    main()
