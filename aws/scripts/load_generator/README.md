# load_generator

Запуск нагрузочного теста шлюза. Скрипт даёт тесту номер (`run id`) и запускает нужное число копий лямбды `llm-gateway-service-load-generator`, не дожидаясь их окончания; вся нагрузка идёт из AWS. Команды запускать из этой папки.

| Команда | Что делает |
|---|---|
| `make start` | спрашивает подтверждение и запускает тест: по умолчанию 1 копия, 10 клиентов, 60 секунд, без стрима |
| `make start workers=4 concurrency=50 duration=300 stream=true` | то же с другой нагрузкой |
| `make logs` | логи лямбды: итог каждой копии — в строке `Worker finished` |
| `make report run=<run id>` | отчёт по запуску после его окончания; несколько запусков — `run="<id1> <id2> <id3>"`, строка таблицы на каждый |

Остальные параметры (`--model`, `--max-tokens`, `--pause`, `--yes`) — через `uv run python cli.py start --help`, но тогда регион надо выставить самому.

Всего клиентов — `workers × concurrency`. Пределы: `concurrency` до 500, `workers` до 100, `duration` от 10 до 780 секунд. Неверные значения скрипт отвергает сам, до AWS ничего не уходит.

Копии, которые AWS не запустил за 2 минуты (не хватило лимита одновременных лямбд в аккаунте), отбрасываются, а не стартуют позже. Если в логах `Worker finished` меньше, чем `workers`, запускай меньше копий.

Запрос, на который шлюз не ответил и через минуту после конца теста, обрывается и считается ошибкой `DrainTimeout`.

## Один раз

- `scripts/.env` с регионом, образец — `scripts/.env.example`.
- Тестовые пользователи и их ключи — `make create` в [`load_users`](../load_users/README.md). Ключи раздаются клиентам по кругу: чтобы у каждого клиента был свой ключ, пользователей нужно не меньше `workers × concurrency`.
- У своего IAM-пользователя — `lambda:InvokeFunction` к `llm-gateway-service-load-generator` и `logs:FilterLogEvents` к `/llm-gateway-service/lambdas/*`. Для `make report` ещё `logs:StartQuery` и `logs:GetQueryResults` к `/llm-gateway-service/lambdas/*` и `/llm-gateway-service/servers`, `cloudwatch:GetMetricData`, `ssm:GetParametersByPath` к `/llm-gateway-service/*`.

## Отчёт

Markdown-таблица, её можно сразу вставить в документ. Цифры берутся из CloudWatch:

| Колонка | Откуда |
|---|---|
| `Clients`, `Seconds`, `Requests`, `Req/s`, `Errors` | итоги копий в логах лямбды |
| `TTFT`, `Latency` | метрики `Ttft` и `Latency` запуска: время глазами клиента, p50 и p95 |
| `Overhead` | логи шлюза, запросы тестовых пользователей с ответом 200: сколько шлюз добавил сверх мока, p50, p95 и максимум |
| `Gateway CPU max`, `Mock CPU max` | `CPUUtilization` машин шлюза и мока, максимум за время запуска |

Под таблицей — ошибки клиентов по видам, ответы шлюза не 200 и копии, которые ещё не закончили. Отчёт по идущему запуску — частичный, его можно повторить после окончания.

Логи шлюза номера запуска не знают: `Overhead` и ответы шлюза — все запросы тестовых пользователей за время запуска. Запуски не должны идти одновременно, иначе эти цифры смешаются.

Метрики CloudWatch хранит 63 дня (подробные — 3 часа, потом всё грубее), логи — месяц: отчёт по запуску старше месяца уже не собрать.

## Где смотреть

- Метрики — CloudWatch → Metrics → `LlmGatewayService/LoadGenerator`, измерения `Run, service`: `Run` = номер запуска из вывода скрипта, `service` = `load-generator`: `Requests`, `Errors`, `Latency`, `Ttft`.
- Логи — `make logs`.
