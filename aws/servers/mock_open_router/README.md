# mock_open_router

## Run locally

From `aws/servers/mock_open_router`:

```bash
docker compose up --build
```

Or without Docker, after `make install` in `aws/`:

```bash
uv run uvicorn app:app --port 8080
```

Check:

```bash
curl -N http://localhost:8080/api/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "openai/gpt-4o-mini", "stream": true, "messages": []}'
```

To send the local gateway's load test users here, set `MOCK_OPEN_ROUTER_BASE_URL=http://localhost:8080/api/v1` in `src/.env`.

## Settings

The `environment` section of `compose.yml`:

| Variable | Default | |
|---|---|---|
| `MOCK_FIRST_TOKEN_SECONDS` | `1.0` | wait before the first token |
| `MOCK_TOKENS_PER_SECOND` | `50` | pace of the rest |
| `MOCK_ANSWER_TOKENS` | `200` | answer length, cut by `max_tokens` |
