# llm-gateway-service

## Local run

1. Copy `src/.env.example` to `src/.env` and fill in:
   - `SECRET_KEY`: any long random string;
   - `OPENROUTER_API_KEY`: the real OpenRouter key.
2. Run:

   ```shell
   make install
   make db
   make migrate
   make run
   ```

- Swagger: http://localhost:8000/api/docs/
- Admin: http://localhost:8000/admin/, create a user with `make superuser`.
