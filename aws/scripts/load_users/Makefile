-include ../.env
-include .env
export

count ?= 1000

# Load test users commands
create:
	uv run python cli.py create --count $(count)
delete:
	uv run python cli.py delete
