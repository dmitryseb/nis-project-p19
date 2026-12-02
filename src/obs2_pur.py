"""Наблюдение 2: оценка Pod Utility Ratio подов R5 за день 30.

В статье PUR = (время жизни пода − keep-alive) / длительность холодного
старта. Время жизни авторы брали из журнала удаления подов, который
не опубликован. По открытым данным первый автор советует считать под
удалённым через минуту после обработки последнего запроса
(sir-lab/data-release, issue #11). Отсюда оценка

    PUR = (конец последнего запроса − время старта) / длительность старта.

Время старта — поле time события старта: первый запрос приходит в среднем
через 15 мс после него и ждёт окончания старта. Конец запроса —
time_frontend + totalCost_frontend, а если time_frontend пусто, то
time_worker + totalCost_worker.

Выборка — поды с запросами в журнале за день 30 и с событием старта
в тот же день, у которых последний запрос обработан раньше последней
KEEP_ALIVE секунды дня (дальше под мог оставаться активным). Остальные
поды в расчёт не входят, причина — в столбце status таблицы подов.

Запуск из корня репозитория:
    python src/obs2_pur.py [--requests DIR] [--cold-starts DIR] [--out DIR]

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
DTYPES = {'funcName': str, 'userID': str}
REQUESTS_URL = 'https://drive.google.com/file/d/102AFIHkEQHuvG8-hZeWHVFqXeeI-a8xS/view'
IN_CALC = 'в расчёте'
NO_START = 'старт раньше дня 30'
NO_START_AT_ALL = 'старта нет за дни 0–30'
LAST_MINUTE = 'последний запрос в последнюю минуту дня'
# Под из отчёта: его PUR сверен вручную по строкам журнала и события старта.
EXAMPLE_POD = ('pool22-300-128-0000030271', '388', '155')  # podID, funcName, userID
EXAMPLE_PUR = 3.090879  # (2592119.512 + 0.002361 − 2592118.357) / 0.374444
BLUE, GRAY, TEXT, GRID = '#257de0', '#666666', '#191919', '#e6e6e6'


def load_requests(path):
    files = sorted(Path(path).glob('*.csv'))
    if not files:
        raise SystemExit(f'Нет журнала запросов R5 в {path}.\n'
                         f'Архив скачивается вручную: {REQUESTS_URL}\n'
                         'Распакуйте его и положите папку с 200 CSV в data/raw/ '
                         'под именем R5-requests.')
    cols = ['time_worker', 'time_frontend', 'funcName', 'userID', 'podID',
            'totalCost_worker', 'totalCost_frontend']
    df = pd.concat([pd.read_csv(f, usecols=cols, dtype=DTYPES) for f in files], ignore_index=True)
    df['request_end'] = (df.time_frontend + df.totalCost_frontend).fillna(
        df.time_worker + df.totalCost_worker)
    return df


def load_cold_starts(path):
    files = sorted(Path(path).glob('*.csv'))
    if not files:
        raise SystemExit(f'Нет холодных стартов R5 в {path}.\n'
                         'Выполните `bash scripts/run_demo.sh`: он скачает и распакует их.\n'
                         'При ручном скачивании архив кладётся в data/raw/R5.zip '
                         '(README.md, раздел «Сокращённый запуск»).')
    return pd.concat([pd.read_csv(f, dtype=DTYPES) for f in files], ignore_index=True)


def pod_table(requests, cold_starts, day=DAY, day_end=DAY_END, keep_alive=KEEP_ALIVE):
    """Таблица на под: первый запрос, конец последнего, число запросов, старт, PUR, статус."""
    starts = cold_starts[cold_starts.day == day]
    if starts.duplicated(KEY).any():
        raise SystemExit('У пода несколько событий старта с той же функцией.')
    earlier = set(map(tuple, cold_starts[cold_starts.day < day][KEY].to_numpy()))
    pods = requests.groupby(KEY, sort=False).agg(
        first_request=('time_worker', 'min'), last_request_end=('request_end', 'max'),
        requests=('request_end', 'size')).reset_index()
    pods = pods.merge(starts[KEY + ['time', 'totalCost_cold_start']], on=KEY, how='left')
    pods['pur'] = (pods.last_request_end - pods.time) / pods.totalCost_cold_start
    pods['status'] = IN_CALC
    without_start = pods.totalCost_cold_start.isna()
    pods.loc[without_start, 'status'] = [
        NO_START if key in earlier else NO_START_AT_ALL
        for key in pods[without_start][KEY].itertuples(index=False, name=None)]
    pods.loc[~without_start & (pods.last_request_end > day_end - keep_alive), 'status'] = LAST_MINUTE
    pods['funcID'] = (pods.funcName + '---' + pods.userID + '---'
                      + pods.podID.str.split('-').str[:3].str.join('-'))
    return pods.sort_values(KEY, ignore_index=True)


def in_calculation(pods):
    return pods[pods.status == IN_CALC]


def summarize(pods, requests_total, cold_events):
    """Показатели по выборке: что вошло в расчёт и что получилось."""
    calc = in_calculation(pods)
    pur, single = calc.pur, calc.requests == 1
    fmt = lambda n: f'{int(n):,}'.replace(',', ' ')
    rows = [
        ('запросов в журнале', fmt(requests_total)),
        ('событий старта в дне 30', fmt(cold_events)),
        ('из них соединены с запросами', fmt(pods.totalCost_cold_start.notna().sum())),
        ('подов в журнале', fmt(len(pods))),
        ('подов в расчёте', fmt(len(calc))),
        (f'без старта в дне 30, старт был раньше (исключены)', fmt((pods.status == NO_START).sum())),
        (f'без старта за дни 0–30 (исключены)', fmt((pods.status == NO_START_AT_ALL).sum())),
        ('запросов в подах без старта', fmt(pods[pods.status.isin([NO_START, NO_START_AT_ALL])].requests.sum())),
        ('последний запрос в последнюю минуту дня (исключены)', fmt((pods.status == LAST_MINUTE).sum())),
        ('подов с одним запросом', f'{fmt(single.sum())} ({single.mean():.1%})'),
        ('медиана PUR', f'{pur.median():.3f}'),
        ('доля PUR < 1', f'{(pur < 1).mean():.1%}'),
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
    ax.plot([pur[0], median], [0.5, 0.5], color=GRAY, linewidth=0.8, linestyle='--')
    ax.plot(median, 0.5, 'o', color=BLUE, markersize=8, markeredgecolor='white',
            markeredgewidth=2, zorder=3)
    ax.annotate(f'медиана {median:.2f}', (median, 0.5), xytext=(10, 0), textcoords='offset points',
                va='center', color=TEXT, fontsize=10)
    ax.set_xscale('log')
    ax.set_xlim(0.1, None)  # как на рис. 17 статьи; шесть подов с оценкой ниже 0,1 не видны
    ax.set_ylim(0, 1.02)
    ax.set_xlabel('PUR')
    ax.set_ylabel('Доля подов')
    ax.set_title(f'R5, день {DAY}: CDF оценки Pod Utility Ratio, подов в расчёте {len(pur):,}'.replace(',', ' '),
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


def check_example_pod(pods):
    row = pods.set_index(KEY).loc[EXAMPLE_POD]
    pur = round(row['pur'], 6)
    print(f'пример, под {EXAMPLE_POD[0]}: время старта {row["time"]:.6f}, '
          f'длительность старта {row["totalCost_cold_start"]:.6f}, '
          f'конец последнего запроса {row["last_request_end"]:.6f}')
    print(f'пример, PUR: ожидалось {EXAMPLE_PUR}, получено {pur}')
    if pur != EXAMPLE_PUR:
        raise SystemExit('Пример разошёлся.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--requests', default=ROOT / 'data/raw/R5-requests')
    parser.add_argument('--cold-starts', default=ROOT / 'datasets/cold_start_dataset/cold_start/R5')
    parser.add_argument('--out', default=ROOT / 'results/checkpoint-2/obs2')
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    requests = load_requests(args.requests)
    cold_starts = load_cold_starts(args.cold_starts)
    pods = pod_table(requests, cold_starts)

    table = pods.rename(columns={'time': 'cold_start_time', 'totalCost_cold_start': 'cold_start_duration'})
    for column in ('first_request', 'last_request_end', 'cold_start_time'):
        table[column] = table[column].round(6)
    table['pur'] = table['pur'].round(6)
    table = table[['podID', 'funcID', 'first_request', 'last_request_end', 'requests',
                   'cold_start_time', 'cold_start_duration', 'pur', 'status']]
    table.to_csv(out / 'pods_day30.csv', index=False, float_format='%.6f')
    summary = summarize(pods, len(requests), int((cold_starts.day == DAY).sum()))
    summary.to_csv(out / 'pur.csv', index=False)
    print(summary.to_string(index=False))
    check_example_pod(pods)
    plot_cdf(pods, out)


if __name__ == '__main__':
    main()
