# Quetz-AI

<p align="center">
  <img src="./optm_Quetz-AI.png" alt="Quetz-AI Banner" width="650"/>
</p>

<p align="center">
  <strong>A hybrid AI coding harness built around local LLMs, curated context, and human-driven development.</strong>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT License"/></a>
  <img src="https://img.shields.io/badge/Python-Backend-3776AB?logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/C%2B%2B23-CLI-00599C?logo=cplusplus&logoColor=white" alt="C++23"/>
  <img src="https://img.shields.io/badge/LLM-Ollama-black?logo=ollama" alt="Ollama"/>
  <img src="https://img.shields.io/badge/Orchestration-LangGraph-1C3C3C" alt="LangGraph"/>
  <img src="https://img.shields.io/badge/Status-Experimental-orange" alt="Experimental"/>
</p>

<p align="center">
  <em>Cloud intelligence. Local execution. Human ownership.</em>
</p>

## Table of Contents

- [What is Quetz-AI?](#what-is-quetz-ai)
- [Motivation](#motivation)
- [Architecture](#architecture)
- [Core Components](#core-components)
  - [Composer / Orchestrator](#composer--orchestrator)
  - [Context Compiler](#context-compiler)
  - [Local Coder](#local-coder)
  - [Cortex (Planned)](#cortex-planned)
- [Execution Workflow](#execution-workflow)
- [Design Philosophy](#design-philosophy)
- [Knowledge Wiki](#knowledge-wiki)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
- [Roadmap](#roadmap)

## What is Quetz-AI?

Quetz-AI is an experimental, hybrid AI coding harness designed to make local LLMs more useful for real-world software development.

Instead of relying on a conventional autonomous coding loop, Quetz-AI separates planning, context preparation, and code generation into specialized components.

The architecture combines:

- **Cloud LLMs** for high-level reasoning, task decomposition, and orchestration.
- **Context Compiler** for understanding development requirements and retrieving relevant knowledge.
- **Local LLMs** for focused code generation, primarily Qwen3-Coder.
- **Cortex (planned)** for selective retrieval of curated project knowledge and coding experience.

The central idea is simple:

> Don't give a small local model more context. Give it better context.

Quetz-AI is designed for small and medium-sized software projects, particularly practical applications developed for small businesses.

It is not intended to replace Claude Code, OpenCode, or other full-scale coding agents.

It is a different approach: a controlled coding partner that produces understandable code while keeping the developer involved in the engineering process.

## Motivation

Running capable coding models locally comes with constraints.

Even relatively large models can become unreliable when operating with limited hardware resources, aggressive quantization, and long agentic iterations.

A conventional coding agent typically accumulates conversation history, tool outputs, file contents, and intermediate reasoning throughout its execution.

Eventually, the context becomes noisy, expensive, or simply too large for the available model.

Quetz-AI explores a different approach:

1. Use a stronger model to understand the overall specification.
2. Decompose the specification into manageable development tasks.
3. Retrieve only the knowledge relevant to each task.
4. Compile a focused prompt for the local model.
5. Execute each task independently, without accumulating conversation history.

This allows the local executor to concentrate on the actual implementation rather than reconstructing the entire project context on every iteration.

The goal is not autonomous software engineering.

The goal is to make local code generation practical, predictable, and useful within a human-driven development workflow.

## Architecture

<p align="center">
  <img src="./quetz-ai_diagram.png" alt="Quetz-AI Architecture Sequence Diagram" width="850"/>
</p>

Quetz-AI follows a hybrid orchestration pattern.

The Composer coordinates the workflow, while specialized components handle context preparation, retrieval, and code generation.

The architecture is intentionally decoupled: the backend handles orchestration and execution, while the terminal client provides an interactive interface.

### High-level flow

```
                  User Specification
                         |
                         v
               +-------------------+
               | Composer /        |
               | Orchestrator      |
               | (Cloud LLM)       |
               +-------------------+
                         |
                  Task decomposition
                         |
                         v
               +-------------------+
               | Context Compiler  |
               |                   |
               | Skills / Wiki     |
               | Task understanding|
               | Prompt synthesis  |
               +-------------------+
                         |
                  Optional retrieval
                         |
                         v
               +-------------------+
               | Cortex (RAG)      |
               | Curated Knowledge |
               +-------------------+
                         |
                  Compiled prompt
                         |
                         v
               +-------------------+
               | Local Coder       |
               | Qwen3-Coder       |
               | Stateless Chain   |
               +-------------------+
                         |
                    Code / Diff
                         |
                         v
               +-------------------+
               | Validation        |
               | Retry / Feedback  |
               +-------------------+
                         |
                         v
                       User
```

## Core Components

### 1. Composer / Orchestrator

The entry point of the system.

Powered by a cloud LLM, the Composer receives the user's specification, understands the intended outcome, and decomposes the work into smaller, actionable development tasks.

It coordinates the execution workflow and delegates specialized responsibilities to other components.

Its responsibilities include:

- Understanding the overall specification.
- Breaking requirements into implementation steps.
- Identifying dependencies between tasks.
- Delegating context preparation.
- Coordinating execution and validation.
- Handling feedback and retries.

The Composer maintains the big picture so the local executor doesn't have to.

### 2. Context Compiler

The Context Compiler is one of the central components of Quetz-AI.

It acts as a specialized subagent responsible for understanding what each task requires and retrieving the relevant information from a curated Markdown knowledge wiki.

Rather than injecting entire documentation files into the prompt, it identifies the necessary concepts, conventions, implementation patterns, and code references.

For each task, it produces a specialized prompt containing:

- Task objective and scope.
- Relevant skills and technical conventions.
- Necessary file paths and implementation references.
- Dependencies and architectural constraints.
- Expected output and acceptance criteria.

The result is a compact, task-specific context that can be passed directly to the local coding model.

The Context Compiler is not simply a vector search engine. It uses reasoning to determine what information matters and how that information should be assembled.

### 3. Local Coder

The Local Coder is responsible for actual code generation.

The primary target is:

- **Qwen3-Coder 30B-A3B (IQ4_XS)**
- Running locally through **Ollama**.

Unlike conventional agentic coding loops, the executor receives a specialized prompt and operates without persistent conversation history.

Its interface is intentionally simple:

```
Input:  Specialized task prompt
Output: Code generation result
```

Each execution is an independent operation.

This design helps prevent unnecessary context accumulation and keeps the local model focused on a well-defined implementation task.

The executor is not expected to produce perfect or production-ready software automatically.

It should produce minimal, understandable code that the developer can inspect, improve, and maintain.

### 4. Cortex (Planned)

Cortex is the planned knowledge retrieval and memory component of Quetz-AI.

Its design is inspired by how human memory works.

When remembering information from a book, a person doesn't necessarily recall every sentence. They may remember the chapter, the page, or a particular concept. Personal notes and annotations provide additional details when needed.

Cortex explores a similar approach to software knowledge.

Instead of indexing everything and retrieving large collections of semantically similar documents, it aims to maintain a selective and curated knowledge base containing:

- Small code snippets.
- Relevant file paths.
- Short technical documentation.
- Architectural decisions.
- Implementation notes and useful summaries.
- Previously encountered solutions and pitfalls.

The objective is to retrieve meaningful references rather than entire documents.

Cortex is still under design and has not yet been implemented.

## Execution Workflow

A typical execution follows these steps:

1. **Specification:** The user describes the desired functionality or modification.
2. **Decomposition:** The Composer breaks the specification into manageable tasks.
3. **Context preparation:** The Context Compiler analyzes each task and consults the knowledge wiki.
4. **Retrieval:** When necessary, Cortex provides additional curated knowledge (planned).
5. **Prompt compilation:** Relevant information is synthesized into a focused prompt.
6. **Code generation:** The Local Coder receives the prompt and generates the implementation.
7. **Validation:** The Composer evaluates the result and can request corrections or another attempt.
8. **Review:** The developer inspects the resulting code and makes further improvements.

Each coding task is executed independently, reducing dependency on accumulated conversational history.

## Design Philosophy

### Minimal code over generated complexity

Quetz-AI favors minimal, readable implementations over unnecessarily elaborate code.

The objective is not to generate the largest possible implementation or anticipate every hypothetical requirement.

The generated code should be understandable enough for a developer to inspect, debug, and improve.

### Context quality over context quantity

More tokens do not necessarily mean better results.

Quetz-AI attempts to maximize the relevance of the information provided to the local model.

A carefully compiled prompt containing the right implementation details can be more useful than thousands of tokens of unrelated documentation.

### Human-driven development

AI is a coding partner, not a replacement for engineering judgment.

The developer remains responsible for reviewing implementations, making architectural decisions, debugging, and improving the codebase.

Quetz-AI is intended to accelerate repetitive implementation work while keeping the developer actively involved.

### Local-first execution

The primary coding model runs locally.

Cloud models are used for orchestration and higher-level reasoning, while code generation is delegated to local infrastructure whenever possible.

This hybrid approach balances reasoning capabilities, resource constraints, and control over the development environment.

### Small, independent components

Each component should have a clearly defined responsibility.

The system should remain modular, replaceable, and understandable without introducing unnecessary abstractions.

## Knowledge Wiki

The Context Compiler reads a curated Markdown wiki under `api/src/api/skills/`.

The wiki is an agent-maintained catalog (`index.md`) of small, distilled skill pages (not repo dumps). Each page records its source, update date, and scope; `sources.md` keeps the source URLs. The agent refreshes a page on demand by distilling its source into the page contract and bumping the catalog row (no manual copy-paste, no background crawler).

```
api/src/api/skills/
  index.md                 # catalog: path | covers | source | updated | status
  sources.md               # provenance (name -> source URL)
  architecture/            clean-architecture, design-patterns, simple-software-patterns
  conventions/             hexagonal-python, hexagonal-typescript
  backend/                 fastapi, pydantic, uvicorn, langchain(+rag/middleware/deps), langgraph(+persistence/hitl/cli)
  frontend/                typescript, react-ts, vite, react-*, tailwind, shadcn*
  infra/                   docker-*, github-actions, postgresql
  cpp/                     cpp, cpp-build-setup, cmake, profilers, sanitizers
  rocm/                    rocm-setup, rocm-docker, rocm-kernel-design, hip, cuda->rocm, gpu-memory-model
  notes/                   laya
```

Pages start as `missing` in the catalog and become `ready` once distilled. Ground truth for versions stays in `pyproject.toml`/`uv.lock` (Python) and `package.json` (frontend). Extend it by adding a source to `sources.md` and a row to `index.md` — no orchestration code changes.

## Tech Stack

| Component | Technology |
|-----------|------------|
| Orchestration | Python, LangGraph, LangChain |
| Backend API | FastAPI, Pydantic |
| Local inference | Ollama |
| Local coding model | Qwen3-Coder |
| Terminal client | C++23, libcurl |
| Knowledge base | Markdown |
| Retrieval / Memory | RAG (Cortex, planned) |

## Getting Started

Quetz-AI is currently an experimental project under active development.

The backend and terminal client are developed independently.

### Requirements

- Python
- uv
- Ollama
- C++23 compiler (GCC or compatible)
- libcurl development libraries

### Installation

```bash
git clone <repository-url>
cd Quetz-AI

uv venv
uv sync
```

### Local model

```bash
ollama pull qwen3-coder:latest
```

### Cloud Composer configuration

Quetz-AI it's done via env file.

Example:

```bash
DEEPSEEK_API_BASE=
DEEPSEEK_API_KEY=
LANGSMITH_API_KEY=
LANGSMITH_TRACING=
LANGSMITH_PROJECT=
```
The cli reads the CHAT_API_URL from via environment variables.
```bash
export CHAT_API_URL="http://localhost:8000"
```
### Start the backend

```bash
uv run uvicorn api.main:app --port 8000 --reload
```

### Build and run the terminal client

```bash
make -C cli            # builds cli/chat-cli
install -Dm755 launch-script.sh ~/.local/bin/quetz-ai
```

Run `quetz-ai` from any project directory: it starts the API (if needed) and launches the CLI with that directory as the workspace.


The terminal client communicates with the backend through an HTTP API and supports interactive execution.

### Available endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/generate` | Start a new execution |


## Roadmap

Quetz-AI is actively evolving. The following are the main areas of development.

- Hybrid cloud/local model architecture.
- Task-oriented execution.
- Context Compiler with Markdown knowledge wiki.
- Stateless local code generation.
- Decoupled FastAPI backend and C++ terminal client.
- Improve task decomposition and context compilation.
- More robust execution and validation workflows.
- Implement Cortex selective knowledge retrieval.
- Improve project indexing and code reference retrieval.
- Expand terminal client capabilities.
- Explore deeper Emacs integration.

## License

MIT License.

Copyright © Oscar Gallardo.
