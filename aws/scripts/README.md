# scripts

Скрипты для работы с локальной машины. У каждого скрипта свой `Makefile` в его папке, команды запускать оттуда.

| Скрипт | Что делает |
|---|---|
| [`load_users`](load_users/README.md) | тестовые пользователи с ключами для нагрузочного теста: в базе шлюза и в `keys.txt` |
| [`load_generator`](load_generator/README.md) | запуск нагрузочного теста шлюза: копии лямбды-генератора в AWS |

## Окружение

- `scripts/.env` — `AWS_REGION` и `AWS_DEFAULT_REGION`, образец в `.env.example`. Скрипты обязательно требуют `AWS_DEFAULT_REGION`: по нему boto3 выбирает регион. Makefile скрипта читает `.env` сам; `python cli.py` без Makefile региона не увидит.
- Доступы к AWS — из обычного профиля AWS.
- Зависимости — в `pyproject.toml`, ставятся вместе с проектом: `make install` в `aws/`.

## Новый скрипт

Папка `<скрипт>/` устроена как лямбда: `cli.py` (click, группа `cli` с подкомандами), `config.py`, `schemas/`, `services/`, `tests/`, `README.md`, `Makefile`. `Makefile` начинается с `-include ../.env`, `-include .env` и `export`. Клиенты и общие схемы — из слоя (`lgs_common`). Путь — в `[tool.ruff] src` в `aws/pyproject.toml`; `make lint` и `make test` в `aws/` находят скрипт сами по `cli.py`.
