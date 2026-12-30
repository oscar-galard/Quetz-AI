# Uvicorn

- Source: https://uvicorn.dev/
- Updated: 2026-12-29
- Scope: uvicorn 0.58.x (this repo), ASGI serving for FastAPI

## Use when
Running/serving an ASGI app (FastAPI/Starlette) locally or in production.

## Rules & API
- CLI: `uvicorn pkg.mod:app` (or `uvicorn main:app`). Key flags: `--host`, `--port`, `--reload` (dev only), `--workers N`, `--log-level`, `--proxy-headers`, `--forwarded-allow-ips`.
- Programmatic: `uvicorn.run("pkg.mod:app", host="0.0.0.0", port=8000)` or `config = uvicorn.Config(...); uvicorn.Server(config).run()`; `await server.serve()` inside an async context.
- Factory: `uvicorn --factory pkg:create_app` when the app is created by a zero-arg callable.
- App import as string (`"main:app"`) is required for reload/workers to re-import correctly.
- Supports HTTP/1.1, WebSockets; HTTP/2 requires appropriate extras/config. Lifespan events handled per ASGI spec.

## Pitfalls
- `--reload` is for development; it watches files and adds overhead—never use with multiple workers in prod.
- `--workers > 1` forks processes; don’t share non-picklable/in-process state across workers. Use a process manager (or containers) for real prod supervision.
- Behind a reverse proxy, set `--proxy-headers` and restrict `--forwarded-allow-ips` or client/URL info will be wrong/spoofable.
- Blocking work in async endpoints stalls the server; offload or use def endpoints/threadpool.
- Gunicorn+uvicorn worker is possible but the old `uvicorn.workers` path is deprecated in favor of `uvicorn-worker`.

## Sources
- https://uvicorn.dev/
- https://uvicorn.dev/settings/
- https://uvicorn.dev/deployment/
