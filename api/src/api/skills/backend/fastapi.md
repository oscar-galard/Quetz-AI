# FastAPI

- Source: https://fastapi.tiangolo.com/
- Updated: 2026-12-29
- Scope: FastAPI 0.1xx (0.168.x in this repo), Pydantic v2, async Python

## Use when
Building HTTP APIs with Python type hints: routing, request/response validation, dependency injection, OpenAPI docs.

## Rules & API
- App: `from fastapi import FastAPI`; `app = FastAPI()`; run with `uvicorn main:app` or `fastapi dev`.
- Path ops: `@app.get/post/put/delete/patch("/path")` on `def` or `async def`. Path params from `{name}` annotations; query params from non-path scalar args; body from Pydantic model params.
- Validation/serialization are Pydantic-driven: annotate params and return types. Use `response_model=` (or return annotation) to shape/filter output; `status_code=` to set default.
- Input: `Query/Path/Body/Header/Cookie/Form/File` from `fastapi` add constraints/metadata. `Depends()` injects callables (sync/async, generators for setup/teardown via `yield`).
- Errors: `raise HTTPException(status_code=..., detail=...)`; custom handlers via `@app.exception_handler`.
- Composition: `APIRouter(prefix=..., tags=...)`, `app.include_router(router)`. Shared deps: router/app `dependencies=[Depends(...)]`.
- Lifespan: `@asynccontextmanager async def lifespan(app): ... yield ...; app = FastAPI(lifespan=lifespan)` for startup/shutdown resources.
- Keep handlers thin; put business logic in plain functions/services. Prefer `async def` for I/O-bound work; plain `def` runs in a threadpool.

## Pitfalls
- A blocking call inside `async def` blocks the event loop; use `await`/async libs or make the handler `def`.
- Don’t reuse mutable default objects in params; use `Field(default_factory=...)` in models / `Query(default_factory=...)` patterns as appropriate.
- Dependency `yield` teardown runs after response; ensure cleanup is safe on exceptions.
- Request body is read once; if you need raw body plus parsed model, design for that explicitly.

## Sources
- https://fastapi.tiangolo.com/tutorial/
- https://fastapi.tiangolo.com/reference/
