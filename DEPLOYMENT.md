# Deploy SupplierIQ to the web

The project is deploy-ready, but publishing it requires a hosting account controlled by you. I cannot create a public deployment or provision a persistent disk without your hosting authorization.

## Render deployment (recommended)
1. Push this project folder to a private GitHub repository.
2. Create a Render account and choose **New → Blueprint**.
3. Connect the repository and let Render read `render.yaml`.
4. Confirm the web service and persistent disk plan, then deploy.
5. In the Render dashboard, set `SECRET_KEY` to a fresh random secret if you replace the generated value.
6. Open the generated `onrender.com` URL. Register or seed accounts using a one-off shell if needed; do not keep demo credentials in a public deployment.

The included blueprint uses a persistent disk for SQLite. SQLite on an ephemeral filesystem loses data on redeploy. For a larger multi-instance production system, migrate to managed PostgreSQL and object storage.

## Docker deployment
```bash
docker build -t supplieriq .
docker run --rm -p 10000:10000 -e SECRET_KEY="replace-with-random-secret" -v supplieriq-data:/app/instance supplieriq
```

## Optional LLM modes
- **Offline default:** `AI_LLM_PROVIDER=none`; TF-IDF retrieval plus citation-first extractive answers.
- **Local model:** Install Ollama on the host, pull a model such as `qwen2.5:3b`, then set `AI_LLM_PROVIDER=ollama`, `OLLAMA_BASE_URL`, and `OLLAMA_MODEL`.
- **Anthropic:** Install the optional SDK (already in requirements), set `AI_LLM_PROVIDER=anthropic` and `ANTHROPIC_API_KEY`. External RAG context is blocked unless `RAG_ALLOW_EXTERNAL_CONTEXT=true` is explicitly set after a privacy review.

Never expose API keys in frontend code or commit `.env` files.
