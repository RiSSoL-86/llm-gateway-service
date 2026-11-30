# load_generator

Запуск нагрузочного теста шлюза. Скрипт даёт тесту номер (`run id`) и запускает нужное число копий лямбды `llm-gateway-service-load-generator`, не дожидаясь их окончания; вся нагрузка идёт из AWS. Команды запускать из этой папки.

| Команда | Что делает |
|---|---|
| `make start` | спрашивает подтверждение и запускает тест: по умолчанию 1 копия, 10 клиентов, 60 секунд, без стрима |
| `make start workers=4 concurrency=50 duration=300 stream=true` | то же с другой нагрузкой |
| `make logs` | логи лямбды: итог каждой копии — в строке `Worker finished` |

Остальные параметры (`--model`, `--max-tokens`, `--pause`, `--yes`) — через `uv run python cli.py start --help`, но тогда регион надо выставить самому.

Всего клиентов — `workers × concurrency`. Пределы: `concurrency` до 500, `workers` до 100, `duration` от 10 до 780 секунд. Неверные значения скрипт отвергает сам, до AWS ничего не уходит.

Копии, которые AWS не запустил за 2 минуты (не хватило лимита одновременных лямбд в аккаунте), отбрасываются, а не стартуют позже. Если в логах `Worker finished` меньше, чем `workers`, запускай меньше копий.

Запрос, на который шлюз не ответил и через минуту после конца теста, обрывается и считается ошибкой `DrainTimeout`.

## Один раз

- `scripts/.env` с регионом, образец — `scripts/.env.example`.
- Тестовые пользователи и их ключи — `make create` в [`load_users`](../load_users/README.md). Ключи раздаются клиентам по кругу: чтобы у каждого клиента был свой ключ, пользователей нужно не меньше `workers × concurrency`.
- У своего IAM-пользователя — `lambda:InvokeFunction` к `llm-gateway-service-load-generator` и `logs:FilterLogEvents` к `/llm-gateway-service/lambdas/*`.

## Где смотреть

- Метрики — CloudWatch → Metrics → `LlmGatewayService/LoadGenerator`, измерения `Run, service`: `Run` = номер запуска из вывода скрипта, `service` = `load-generator`: `Requests`, `Errors`, `Latency`, `Ttft`.
- Логи — `make logs`.
