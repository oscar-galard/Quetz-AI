# LangGraph (1.3)

## When to use

Stateful multi-step agents, conditional routing, tool loops, persistence, and
token streaming. Installed here: `langgraph 1.3.6` (see `uv.lock`).

## Current API

- State: `TypedDict` with `Annotated[list, add_messages]` from
  `langgraph.graph.message` to append messages instead of replacing them.
- Graph: `StateGraph(State)`, `add_node`, `add_edge`, `add_conditional_edges`,
  `START`, `END` from `langgraph.graph`. Nodes are functions `(state) -> dict`
  returning partial state; compile with `graph.compile(checkpointer=...)`.
- Routing: a conditional edge function inspects the last message and returns
  one of the edge mapping keys (or `END`). Use `getattr(last, "tool_calls", None)`
  to detect tool calls; do not inspect the user's text after an LLM node, since
  the last message is then the assistant's reply.
- Tools: `ToolNode([...])` from `langgraph.prebuilt` executes every tool call
  in the last `AIMessage` and emits `ToolMessage`s. Standard loop:
  `agent -> (tool_calls ? tools : END)`, `tools -> agent`.
- Persistence: `MemorySaver` from `langgraph.checkpoint.memory`; pass
  `config={"configurable": {"thread_id": ...}}` to `ainvoke` / `astream`.
- Streaming: `graph.astream(..., stream_mode="messages")` yields
  `(AIMessageChunk, metadata)`. Filter `isinstance(msg, AIMessageChunk) and
  msg.content` for user-facing text; tool-call chunks usually have empty
  content.

## Pitfalls

- Unbounded tool loops hit the graph recursion limit; make tool outcomes
  terminate (return an error string instead of re-requesting a call).
- If multiple nodes emit user-facing text in one turn, streaming shows all of
  them. Route before the answering node or emit empty content on handoff turns.
- Mock node invoke functions (`api.graph.invoke_*`) in tests instead of the
  built graph, and assert the routed node was called.

## Sources

- https://docs.langchain.com/oss/python/langgraph/quickstart
- https://docs.langchain.com/oss/python/langgraph/streaming
- https://github.com/langchain-ai/langchain-skills
