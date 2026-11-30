services := $(patsubst services/%/handler.py,%,$(wildcard services/*/handler.py))
scripts := $(patsubst scripts/%/cli.py,%,$(wildcard scripts/*/cli.py))
servers := $(patsubst servers/%/app.py,%,$(wildcard servers/*/app.py))
packages := cdk layers/common/python layers/common/tests $(addprefix services/,$(services)) $(addprefix scripts/,$(scripts)) $(addprefix servers/,$(servers))

install:
	uv sync --all-packages

lint:
	uv run ruff check
	uv run ruff format --check
	make typecheck
typecheck:
	$(foreach package,$(packages),uv run mypy $(package) &&) exit 0
test:
	uv run pytest layers/common --cov=layers/common/python
	$(foreach service,$(services),uv run pytest services/$(service) --cov=services/$(service) &&) exit 0
	$(foreach script,$(scripts),uv run pytest scripts/$(script) --cov=scripts/$(script) &&) exit 0
	$(foreach server,$(servers),uv run pytest servers/$(server) --cov=servers/$(server) &&) exit 0

synth:
	cd layers && make build.common
	cd cdk && cdk synth --quiet
diff:
	cd layers && make build.common
	cd cdk && cdk diff --all
deploy:
	cd layers && make build.common
	cd cdk && cdk deploy --all
