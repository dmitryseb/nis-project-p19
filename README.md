# P19. Serverless Cold Starts: проверка обобщений на производственных трассах

**Проектное задание:** [P19. Serverless Cold Starts: проверка обобщений на производственных трассах](https://distsys.ru/osukhoroslov/nis2/src/branch/main/project-tasks/p19-serverless-cold-starts.md)

**Участники:**

- Илья Бурков
- Дмитрий Сергиенко
- Антон Черный

**Репозиторий:** [dmitryseb/nis-project-p19](https://github.com/dmitryseb/nis-project-p19)

## Запуск второй контрольной точки

Нужны Bash, curl и окружение из [environment.yml](environment.yml). На новой машине выполните `conda env create -f environment.yml` и `conda activate trace-analysis`. Скрипт также поддерживает локальное окружение `.conda/`, созданное для демо первой точки. Если оно уже существует, для запуска тестов обновите его командой `conda env update -p .conda -f environment.yml`.

В ветке `nis/checkpoint-2` из корня проекта:

```bash
bash scripts/run_checkpoint2.sh
```

Команда проверяет [исходные файлы](data/README.md), выполняет наблюдения 1 и 2 на Huawei R5 с их встроенными проверками и сравнивает длительности холодных стартов AFaaS и R5. Затем она выполняет **наблюдение 4 на R2–R5 и AFaaS** для окон 1, 15 и 60 минут, сохраняет сравнение и запускает тесты. При повторном запуске загрузчик использует проверенные локальные файлы.

Для длительности старта доступны [медианы и p95](results/checkpoint-2/afaas/summary.csv) и [CDF](results/checkpoint-2/afaas/cold-start-cdf.png). В наблюдении 4 [расчёт для R5](src/obs4_aggregation.py) строит [корреляции по периодам](results/checkpoint-2/obs4/R5/rho.csv); для R2–R4 результаты лежат в соседних папках `results/checkpoint-2/obs4/<регион>/`. [Расчёт для AFaaS](src/obs4_afaas.py) сопоставляет сутки AFaaS с 31 днём R5 по той же методике. [Таблица сравнения](results/checkpoint-2/afaas/obs4/rho.csv) и [график](results/checkpoint-2/afaas/obs4/rho-by-step.png) входят в [отчёт КТ2](nis/checkpoints/02.md#наблюдение-4-на-afaas). Команда `python -m pytest -q tests` запускает [проверки агрегации и знака корреляции](tests/test_obs4_aggregation.py).


## Сокращённый запуск

Демо проверяет запуск авторского примера на одном произвольно выбранном
наборе данных. Регионы и разрезы для наблюдений зафиксированы
в [плане эксперимента](nis/experiment-plan.md).

Нужны Conda, Bash, curl и unzip. Команда выполняется из корня командного
репозитория `dmitryseb/nis-project-p19`, в ветке `nis/checkpoint-1`:

```bash
bash scripts/run_demo.sh
```

Скрипт создаёт окружение из `environment.yml`, если его ещё нет, скачивает
и распаковывает данные демо при необходимости, выполняет первый раздел авторского
notebook и сохраняет график и числовую сводку. Если все 31 CSV уже на месте,
скачивание и распаковка пропускаются. Если есть только архив, он используется
повторно. Расчёт выполняется при каждом запуске.

Ожидаемый результат: 805 745 событий за 31 день, медиана 0.447381 с,
p95 ≈ 4.192305 с. [Подробная инструкция](docs/demo.md).

Если автоматическое скачивание не удалось, скачайте
[архив данных демо с Google Drive авторов](https://drive.google.com/file/d/1ah7nj5fyedMpOeaFgNVA7oMx3815D8BZ/view),
положите архив в `data/raw/R5.zip` относительно корня репозитория и повторите
`bash scripts/run_demo.sh`. Скрипт использует этот архив без повторного скачивания.

## Навигация

- [Описание проекта](nis/project.md)
- [План эксперимента](nis/experiment-plan.md)
- [Контрольная точка 1](nis/checkpoints/01.md)
- [Контрольная точка 2](nis/checkpoints/02.md)
- [Контрольная точка 3](nis/checkpoints/03.md)
- [Состояние проекта](nis/status.md)
- [Результаты](nis/results.md)
- [Финальная версия](nis/final.md)
- [Код](src)
- [Тесты](tests/)
- [Данные и контрольные суммы](data/README.md)
