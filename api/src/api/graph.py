import json
from pathlib import Path
from typing import Annotated, Literal

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import ToolException
from typing_extensions import TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from .chains.coder import invoke_coder
from .chains.composer import invoke_composer
from .chains.context_compiler import invoke_context_compiler
from .tools import (
    _workspace,
    code_now,
    create_step_plan,
    read_project_file,
    read_skill_file,
    run_plan,
    write_skill_file,
)


class ChatState(TypedDict):
    messages: Annotated[list, add_messages]

def after_composer(state: ChatState) -> Literal["composer_tools", "END"]:
    if getattr(state["messages"][-1], "tool_calls", None):
        return "composer_tools"
    return "END"

def _plan_compiled(workspace: Path) -> bool:
    try:
        plan = json.loads((workspace / "plan.json").read_text(encoding="utf-8"))
        steps = plan.get("steps") or []
    except (OSError, json.JSONDecodeError):
        return False
    return bool(steps) and all(
        isinstance(s, dict)
        and isinstance(s.get("path"), str) and s["path"].strip()
        and isinstance(s.get("prompt"), str) and s["prompt"].strip()
        for s in steps
    )

def after_composer_tools(state: ChatState, config: RunnableConfig) -> Literal["composer_agent", "context_subagent", "coder_agent"]:
    messages = state["messages"]
    last_user = max((i for i, m in enumerate(messages) if isinstance(m, HumanMessage)), default=-1)
    recent = messages[last_user + 1:]
    if any(isinstance(m, ToolMessage) and m.name == "create_step_plan" for m in recent):
        return "context_subagent"
    if any(isinstance(m, ToolMessage) and m.name == "run_plan" for m in recent):
        return "coder_agent" if _plan_compiled(_workspace(config)) else "context_subagent"
    if any(isinstance(m, ToolMessage) and m.name == "code_now" and m.status != "error" for m in recent):
        return "coder_agent"
    return "composer_agent"

async def composer_node(state: ChatState, config: RunnableConfig) -> dict:
    return {"messages": [await invoke_composer(state["messages"], str(_workspace(config)))]}

async def context_c_node(state: ChatState, config: RunnableConfig) -> dict:
    reply = await invoke_context_compiler(state["messages"], str(_workspace(config)), config=config)
    return {"messages": [reply]}

async def coder_node(state: ChatState, config: RunnableConfig) -> dict:
    workspace = _workspace(config)
    messages = state["messages"]
    last_user = max((i for i, m in enumerate(messages) if isinstance(m, HumanMessage)), default=-1)
    for msg in reversed(messages[last_user + 1:]):
        if isinstance(msg, ToolMessage) and msg.name == "code_now" and msg.status != "error":
            await invoke_coder(msg.content, str(workspace), config)
            return {"messages": [AIMessage(content="Done.")]}
    plan = json.loads((workspace / "plan.json").read_text(encoding="utf-8"))
    writer = get_stream_writer()
    results = []
    failures = []
    for step in plan.get("steps", []):
        rel = step["path"]
        target = workspace / rel
        before = target.stat().st_mtime_ns if target.is_file() else None
        reply = await invoke_coder(step["prompt"], str(workspace), config)
        after = target.stat().st_mtime_ns if target.is_file() else None
        reasons = []
        if after is None or after == before:
            reasons.append("file was not written")
        for bad in getattr(reply, "invalid_tool_calls", None) or []:
            reasons.append(f"invalid tool call {bad.get('name')}: {bad.get('error')}")
        if (getattr(reply, "response_metadata", None) or {}).get("done_reason") == "length":
            reasons.append("model output hit length/context limit")
        if reasons:
            line = f"{rel}: {'; '.join(reasons)}"
            failures.append(line)
            writer(f"⚠ {line}")
        else:
            results.append(rel)
            writer(f"✓ wrote {rel}")
    summary = f"Done. Wrote {len(results)} files: {', '.join(results)}." if results else "Done."
    if failures:
        summary += "\nSteps that need attention:\n- " + "\n- ".join(failures)
    return {"messages": [AIMessage(content=summary)]}

builder = StateGraph(ChatState)
builder.add_node("composer_agent", composer_node)
builder.add_node(
    "composer_tools",
    ToolNode(
        [read_project_file, read_skill_file, write_skill_file, create_step_plan, run_plan, code_now],
        handle_tool_errors=(ToolException,),
    ),
)
builder.add_node("context_subagent", context_c_node)
builder.add_node("coder_agent", coder_node)
builder.add_edge(START, "composer_agent")
builder.add_conditional_edges(
    "composer_agent",
    after_composer,
    {"composer_tools": "composer_tools", "END": END},
)
builder.add_conditional_edges(
    "composer_tools",
    after_composer_tools,
    {
        "composer_agent": "composer_agent",
        "context_subagent": "context_subagent",
        "coder_agent": "coder_agent",
    },
)
builder.add_edge("context_subagent", END)
builder.add_edge("coder_agent", END)

graph = builder.compile(checkpointer=MemorySaver())
