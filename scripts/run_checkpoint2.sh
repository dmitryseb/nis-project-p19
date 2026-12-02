#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
if (( $# )); then
    echo "Использование: bash scripts/run_checkpoint2.sh" >&2
    exit 2
fi
if [[ -x .conda/bin/python ]]; then
    python=.conda/bin/python
else
    python=python
fi
export MPLBACKEND=Agg
export MPLCONFIGDIR="$PWD/.cache/matplotlib"
export PYTHONUNBUFFERED=1
mkdir -p "$MPLCONFIGDIR"

echo "Загрузка данных и проверка контрольных сумм"
"$python" src/load_checkpoint2.py
echo "Наблюдение 1: две схемы весов и ручная проверка"
"$python" src/obs1_weights.py
echo "Наблюдение 2: оценка PUR и проверка на одном поде"
"$python" src/obs2_pur.py
echo "AFaaS и Huawei R5: медиана, p95 и CDF"
"$python" src/afaas_cold_starts.py

for region in R2 R3 R4 R5; do
    echo "Наблюдение 4: корреляция на $region в окнах 1, 15 и 60 минут"
    "$python" src/obs4_aggregation.py --region "$region"
done
echo "Наблюдение 4: корреляция на AFaaS и сравнение с R5"
"$python" src/obs4_afaas.py
echo "Проверка расчётов на тестовых данных"
if [[ ! -f tests/test_obs4_aggregation.py ]]; then
    echo "Отсутствует обязательный файл tests/test_obs4_aggregation.py" >&2
    exit 1
fi
"$python" -m pytest -q tests
echo "Результаты КТ2: results/checkpoint-2/"
echo "Сравнение AFaaS и R5 по наблюдению 4: results/checkpoint-2/afaas/obs4/"
