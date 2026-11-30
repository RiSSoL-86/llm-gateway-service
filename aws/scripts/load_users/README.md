# load_users

Тестовые пользователи для нагрузочного теста. Скрипт через SSM запускает Django-команду в контейнере шлюза на сервере 1: она создаёт пользователей с ключами в базе и кладёт открытые ключи в `keys.txt` бакета ключей (его имя — в SSM `/llm-gateway-service/load-generator/keys/name`), откуда их берёт `load_generator`. Команды запускать из этой папки.

| Команда | Что делает |
|---|---|
| `make create` | спрашивает подтверждение, удаляет прежних тестовых пользователей и создаёт 1000 новых, `keys.txt` переписывается |
| `make create count=200` | то же, но 200 пользователей (до 10000) |
| `make delete` | спрашивает подтверждение, удаляет всех тестовых пользователей и `keys.txt` |

Скрипт печатает то, что ответил сервер, например `Created 1000 load test users, keys in s3://…/keys.txt`. Если сервер ответил ошибкой, скрипт печатает её и завершается с кодом 1. Тестовые пользователи видны в админке по фильтру `load test user`.

## Один раз

- `scripts/.env` с регионом, образец — `scripts/.env.example`.
- У своего IAM-пользователя:
  - `ssm:GetParameter` к `arn:aws:ssm:<регион>:<аккаунт>:parameter/llm-gateway-service/*`;
  - `ssm:SendCommand` к инстансу сервера и к документу `arn:aws:ssm:<регион>::document/AWS-RunShellScript`;
  - `ssm:GetCommandInvocation`.
- На сервере — шлюз с миграцией `users.0002_user_is_load_test` и стек `llm-gateway-service-servers` с правом писать `keys.txt`.
