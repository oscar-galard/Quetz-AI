# LangChain (1.x)

## When to use

Chains, prompt templates, chat models, tool schemas, and message types.
Installed here: `langchain-core 1.9.6`, `langchain-openai 1.8.11` (see `uv.lock`).

## Current API

- Tools: `@tool` from `langchain_core.tools`. The docstring becomes the tool
  description sent to the model; type hints become the JSON schema. Keep tool
  return values strings or JSON-serializable.
- Binding: `llm.bind_tools([...])` attaches tool schemas. The model returns an
  `AIMessage` with `.tool_calls` — a list of `{name, args, id}` dicts.
- Prompts: `ChatPromptTemplate.from_messages([("system", "..."),
  MessagesPlaceholder("messages")])`, composed with `| llm` and invoked with
  `.ainvoke({"messages": messages})`.
- Messages: `langchain_core.messages` (`HumanMessage`, `AIMessage`,
  `ToolMessage`, `AIMessageChunk`). LangChain 1.x also exposes convenience
  imports (`langchain.tools`, `langchain.messages`,
  `langchain.chat_models.init_chat_model`) when the `langchain` package is
  installed; this project uses `langchain_core.*`.
- Secrets: load API keys from the environment (`.env` + `python-dotenv`), never
  hardcode or commit them.

## Pitfalls

- Every assistant `tool_calls` entry must be answered by a `ToolMessage` with
  the matching `tool_call_id` before the next model call; OpenAI-compatible
  APIs reject histories with unpaired calls.
- Tool descriptions drive selection accuracy. A vague description causes wrong
  or missing tool calls; bound tools must match the tools in the graph's
  `ToolNode`.

## Sources

- https://docs.langchain.com/oss/python/langchain/tools
- https://docs.langchain.com/oss/python/langgraph/quickstart
- https://github.com/langchain-ai/langchain-skills
