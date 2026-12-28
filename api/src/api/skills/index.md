# Coding Harness Skills

Curated, version-aware guidance for this coding harness's stack. Keep these
files in sync with the project's dependencies; answers are grounded only in
what is documented here.

## Directory Guide

| File | Covers |
|---|---|
| langchain.md | LangChain 1.x / langchain-core: tools, prompts, chat models, messages |
| langgraph.md | LangGraph 1.3: StateGraph, routing, ToolNode, checkpointers, streaming |
| typescript.md | TypeScript 6.x/7.x: tsconfig defaults, strict typing, modules, Vite |
| react-ts.md | React 19 + TypeScript + Vite: props, hooks, ref-as-prop, performance |

## Retrieval Guidelines

1. Start here and select the skill files matching the task's technologies.
2. Read multiple files when a task spans layers (for example LangGraph + TypeScript).
3. For Python, treat installed versions in `pyproject.toml` / `uv.lock` as
   ground truth; for frontend work, check `package.json`.
4. Answer only from documented files. If a detail is missing here, say so and
   point to the official docs link in the relevant skill file.
5. Never invent APIs, package names, config flags, or version numbers.

## Upstream skill collections used as references (MIT)

- https://github.com/langchain-ai/langchain-skills
- https://github.com/vercel-labs/agent-skills
- https://github.com/AsyrafHussin/agent-skills
