# Skill Wiki

Curated, version-aware guidance for this project's stack. The agent keeps these
pages current (distill source → write page → bump the row below); humans don't
hand-edit them except to correct mistakes.

## How to use (agent)

1. Read this file first. Pick the rows matching the task.
2. Read the linked page(s). Read multiple when a task spans layers.
3. Ground truth: Python facts follow `pyproject.toml` / `uv.lock`; frontend
   follows `package.json`. A page's `Scope` states what it was distilled for.
4. Answer only from pages marked `ready`. If a page is `missing` or a detail is
   absent, say so and use the source link from `sources.md` (or the official
   docs) — do not invent APIs, flags, or versions.
5. To refresh a page: read its source(s) in `sources.md`, distill into the page
   contract below, write the page, then update its row here (`status`, `updated`).

## Page contract

Every page uses this shape (kept small; distilled, not a repo dump):

```
# <name>
- Source: <url(s)>
- Updated: YYYY-MM-DD
- Scope: <lib/version/topic>

## Use when
## Rules & API
## Pitfalls
## Sources
```

## Catalog

| Path | Covers | Source | Updated | Status |
|---|---|---|---|---|
| `architecture/clean-architecture.md` | Clean/layered architecture boundaries | wshobson/agents | - | missing |
| `architecture/design-patterns.md` | GoF & practical design patterns | gastonmorixe/software-best-design-patterns-skill | - | missing |
| `architecture/simple-software-patterns.md` | Simple/low-complexity patterns | thecsdoctor/simple-software-patterns | - | missing |
| `conventions/hexagonal-python.md` | Hexagonal/ports-adapters in Python | Remy349/skills | - | missing |
| `conventions/hexagonal-typescript.md` | Hexagonal/ports-adapters in TypeScript | Remy349/skills | - | missing |
| `backend/fastapi.md` | FastAPI routing, deps, validation | fastapi/fastapi | 2026-12-29 | ready |
| `backend/pydantic.md` | Pydantic v2 models & validation | pydantic/pydantic | 2026-12-29 | ready |
| `backend/uvicorn.md` | Uvicorn serving/config | uvicorn.dev | 2026-12-29 | ready |
| `backend/langchain.md` | LangChain 1.x core (tools, prompts, models, messages) | docs.langchain.com + langchain-skills | 2026-05-13 | ready |
| `backend/langchain-rag.md` | LangChain RAG patterns | langchain-ai/langchain-skills | - | missing |
| `backend/langchain-middleware.md` | LangChain middleware | langchain-ai/langchain-skills | - | missing |
| `backend/langchain-dependencies.md` | LangChain deps/packaging | langchain-ai/langchain-skills | - | missing |
| `backend/langgraph.md` | LangGraph 1.x graphs, state, routing, persistence | docs.langchain.com + langchain-skills | 2026-05-13 | ready |
| `backend/langgraph-persistence.md` | LangGraph checkpointers/store | langchain-ai/langchain-skills | - | missing |
| `backend/langgraph-human-in-the-loop.md` | LangGraph interrupts/HITL | langchain-ai/langchain-skills | - | missing |
| `backend/langgraph-cli.md` | LangGraph CLI | langchain-ai/langchain-skills | - | missing |
| `frontend/typescript.md` | TypeScript 6.x defaults, tsconfig, modules | typescriptlang.org | 2026-05-13 | ready |
| `frontend/react-ts.md` | React 19 + TypeScript + Vite patterns | react.dev + vite.dev | 2026-05-13 | ready |
| `frontend/vite.md` | Vite config/build | antfu/skills | - | missing |
| `frontend/react-best-practices.md` | React perf & best practices | vercel-labs/agent-skills | - | missing |
| `frontend/react-composition-patterns.md` | React composition patterns | vercel-labs/agent-skills | - | missing |
| `frontend/tailwind.md` | Tailwind CSS patterns & best practices | PaulRBerg + AsyrafHussin | - | missing |
| `frontend/shadcn.md` | shadcn/ui usage | shadcn-ui/ui | - | missing |
| `frontend/shadcn-migrate-radix-to-base.md` | shadcn radix→base migration | shadcn-ui/ui | - | missing |
| `infra/docker-build-strategies.md` | Docker build strategies | docker/skills | - | missing |
| `infra/docker-compose-patterns.md` | Docker Compose patterns | docker/skills | - | missing |
| `infra/docker-project-foundations.md` | Docker project foundations | docker/skills | - | missing |
| `infra/github-actions.md` | GitHub Actions workflows | Mohameddhiab/github-actions-skill | - | missing |
| `infra/postgresql.md` | PostgreSQL usage & best practices | supabase + gburd | - | missing |
| `cpp/cpp.md` | Modern C++ (C++23) & standards | cppreference + Core Guidelines | 2026-12-29 | ready |
| `cpp/cpp-build-setup.md` | C++ project setup | CppCoreGuidelines | 2026-12-29 | ready |
| `cpp/cmake.md` | CMake | cmake.org | 2026-12-29 | ready |
| `cpp/profilers.md` | Profiling tools | mohitmishra786 | - | missing |
| `cpp/sanitizers.md` | Sanitizers (ASan/UBSan/TSan) | clang.llvm.org | 2026-12-29 | ready |
| `rocm/rocm-setup.md` | ROCm install/doctor/setup | amd/skills + yechua-silva | - | missing |
| `rocm/rocm-docker.md` | ROCm in Docker | yechua-silva/amd-rocm-skills | - | missing |
| `rocm/rocm-kernel-design.md` | ROCm kernel design | LJ-underdog/agent_skill | - | missing |
| `rocm/moat_cuda_to_rocm.md` | CUDA→ROCm porting | amd/skills | - | missing |
| `rocm/hip_rocm.md` | HIP/ROCm programming | mohitmishra786 | - | missing |
| `rocm/gpu_memory_model.md` | GPU memory model | mohitmishra786 | - | missing |
| `notes/laya.md` | Laya (local decision model) | yanng/yanng-laya-skill | 2026-05-13 | ready |

See `sources.md` for full source URLs and merge notes.
