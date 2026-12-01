-include ../.env
-include .env
export

workers ?= 1
concurrency ?= 10
duration ?= 60
stream ?= false

# Load test commands
start:
	uv run python cli.py start --workers $(workers) --concurrency $(concurrency) --duration $(duration) --stream $(stream) $(if $(ramp),--ramp $(ramp))
report:
	uv run python cli.py report $(run)
logs:
	aws logs tail /llm-gateway-service/lambdas/load-generator --since 15m --follow
