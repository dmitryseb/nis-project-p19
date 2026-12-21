# Данные второй контрольной точки

[Загрузчик](../src/load_checkpoint2.py) сначала ищет исходный файл под указанным именем в `data/raw/`. Если файла нет, он скачивает его по ссылке. В обоих случаях перед обработкой проверяется SHA256. При ручном скачивании двух архивов Huawei переименуйте архив запросов в `R5-requests.zip`: на Google Drive оба названы `R5.zip`.

| Набор | Источник | Имя в `data/raw/` | Размер, байт | SHA256 |
|---|---|---|---:|---|
| Huawei R5, холодные старты | [Архив авторов](https://drive.google.com/file/d/1ah7nj5fyedMpOeaFgNVA7oMx3815D8BZ/view) | `R5.zip` | 56 834 610 | `dadea4f0e5df629f016bb30144baf97d996f93ac487a161f713fb7f5f05e8bf0` |
| Huawei R5, журнал запросов | [Архив авторов](https://drive.google.com/file/d/102AFIHkEQHuvG8-hZeWHVFqXeeI-a8xS/view) | `R5-requests.zip` | 269 637 125 | `5825f74443cf6e4f5df264f8c94d439fc9eae576399f9786a50ca4cb3316e60d` |
| Huawei R2, холодные старты | [Архив авторов](https://drive.google.com/file/d/1qjnBBH_yEOnxAG5vFPQwx6xyITZrrP8L/view) | `R2.zip` | 149 200 756 | `b5bb9105d097fb2805203a553703b297be386f2d85aacc673d3a3b917d59a4c5` |
| Huawei R3, холодные старты | [Архив авторов](https://drive.google.com/file/d/1WlUk-tQLao6mU0FoMx9YO2-HIMevEDjX/view) | `R3.zip` | 20 636 393 | `3cf5cea4ee81935f5dd8ccccd129da87a298607db318080734827face8f5a49c` |
| Huawei R4, холодные старты | [Архив авторов](https://drive.google.com/file/d/1YywoClXTZ1Q0jKfB2Y3Hgu0xh0lrDoBZ/view) | `R4.zip` | 106 969 021 | `d69cb19f880e17f373333216f90ff5db87a9f20096d21c3eb18b767e86b135ba` |
| Ant Group AFaaS, холодные старты | [CSV авторов](https://mdn.alipayobjects.com/rms_9e20d4/uri/file/as/20250420.csv) | `20250420.csv` | 37 968 916 | `eefd04b3115469ec342fc9a8f184b51d4e527beb3f20fe39f1cc16b3afec5c0f` |

| Проверенный вход | После подготовки | Поля для расчётов |
|---|---|---|
| R5, 805 745 стартов за дни 0–30 | 31 CSV в `datasets/cold_start_dataset/cold_start/R5/` | Длительность `totalCost_cold_start` в секундах. Для наблюдения 4 время `time` задаёт окно, день — период, а `deployCodeCost`, `deployDependencyCost`, `schedulingCost` и `podAllocationCost` входят в матрицу корреляций |
| R2, R3, R4: 2 072 823, 308 605 и 1 619 285 стартов за дни 0–30 | По 31 CSV в `datasets/cold_start_dataset/cold_start/<регион>/` | Те же поля, что у R5, для наблюдения 4 |
| R5, 3 448 259 запросов за день 30 | 200 CSV в `data/raw/R5-requests/` | Время `time_worker` в секундах, ключ из `podID`, `funcName`, `userID` |
| AFaaS, 195 917 стартов с меткой дня `20250420` | Один исходный CSV в `data/raw/` | Для распределения длительности берём все строки и переводим `total_cost(ms)` в секунды. Для наблюдения 4 формируем окна по `time`: на 20 апреля приходится 195 915 событий |

Все строки файла AFaaS помечены датой 20 апреля 2025 года. Для расчёта по временным окнам мы отобрали события по времени старта `time`. В сравнении каждое событие имеет одинаковый вес.

## Этапы холодного старта в Huawei R5 и AFaaS

В Huawei R5 полная длительность холодного старта (`totalCost_cold_start`) складывается из времени выделения pod, развёртывания кода, загрузки зависимостей и накладных расходов. В последние входят сеть, маршрутизация и планирование. [Схема Huawei](https://github.com/sir-lab/data-release/blob/84a9d7727aefed486ea69e022b5ed2476d588700/README_data_release_2025.md#huawei-public-cold-starts)

В AFaaS вместе с полной длительностью (`total_cost(ms)`) опубликовано время выделения pod, развёртывания кода и создания экземпляра функции. Выделение pod авторы относят к затратам на планирование. Отдельных значений для загрузки зависимостей, сети и маршрутизации в трассе нет. По этим полям нельзя установить, какая часть этой работы вошла в полную длительность старта. [Схема AFaaS](https://github.com/antgroup/AFaaS#ant-group-public-cold-starts)
