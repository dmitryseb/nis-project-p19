"""Тест наблюдения 4 на маленьких данных с известным знаком ρ.

В окне k (k = 1..10) ровно k холодных стартов. Если длительность старта
растёт с k, ρ(длительность, число стартов) = 1; если убывает, ρ = −1.
Ещё проверяется, что окна правильно считают число стартов и среднюю длительность.

Запуск из корня репозитория:
    python -m pytest -q tests
"""
import math
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'src'))
from obs4_aggregation import COLUMNS, spearman, windows


def small_example(duration, step=60):
    rows = [(k * 60 + i, duration(k)) for k in range(1, 11) for i in range(k)]
    frame = pd.DataFrame(rows, columns=['time', 'totalCost_cold_start'])
    for column in COLUMNS:
        if column not in ('totalCost_cold_start', 'num_cold_starts'):
            frame[column] = 0.0
    return windows(frame, step)


def test_windows():
    series = small_example(lambda k: 0.1 * k)
    assert list(series.num_cold_starts) == list(range(1, 11))
    assert all(math.isclose(a, 0.1 * k) for k, a in zip(range(1, 11), series.totalCost_cold_start))


def rho(duration):
    series = small_example(duration)
    return spearman(series.totalCost_cold_start, series.num_cold_starts)[0]


def test_spearman_positive():
    assert math.isclose(rho(lambda k: 0.1 * k), 1.0)


def test_spearman_negative():
    assert math.isclose(rho(lambda k: 1.0 / k), -1.0)
