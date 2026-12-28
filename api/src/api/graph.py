import json
from typing import Annotated, Literal

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import ToolException
from typing_extensions import TypedDict

from langgraph.checkpoint.memory import MemorySaver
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
    handoff_to_context_compiler,
    read_project_file,
    read_skill_file,
    run_plan,
    write_project_file,
)


class ChatState(TypedDict):
    messages: Annotated[list, add_messages]

def after_composer(state: ChatState) -> Literal["composer_tools", "END"]:
    if getattr(state["messages"][-1], "tool_calls", None):
        return "composer_tools"
    return "END"

def after_composer_tools(state: ChatState) -> Literal["composer_agent", "context_subagent", "coder_agent"]:
    messages = state["messages"]
    last_user = max((i for i, m in enumerate(messages) if isinstance(m, HumanMessage)), default=-1)
    recent = messages[last_user + 1:]
    if any(isinstance(m, ToolMessage) and m.name == "create_step_plan" for m in recent):
        return "context_subagent"
    if any(isinstance(m, ToolMessage) and m.name == "run_plan" for m in recent):
        return "coder_agent"
    if any(isinstance(m, ToolMessage) and m.name == "code_now" and m.status != "error" for m in recent):
        return "coder_agent"
    if any(isinstance(m, ToolMessage) and m.name == "handoff_to_context_compiler" for m in recent):
        return "context_subagent"
    return "composer_agent"

def has_tool_calls(state: ChatState) -> Literal["context_tools", "END"]:
    if getattr(state["messages"][-1], "tool_calls", None):
        return "context_tools"
    return "END"

async def composer_node(state: ChatState, config: RunnableConfig) -> dict:
    return {"messages": [await invoke_composer(state["messages"], str(_workspace(config)))]}

async def context_c_node(state: ChatState, config: RunnableConfig) -> dict:
    return {"messages": [await invoke_context_compiler(state["messages"], str(_workspace(config)))]}

async def coder_node(state: ChatState, config: RunnableConfig) -> dict:
    workspace = _workspace(config)
    messages = state["messages"]
    last_user = max((i for i, m in enumerate(messages) if isinstance(m, HumanMessage)), default=-1)
    for msg in reversed(messages[last_user + 1:]):
        if isinstance(msg, ToolMessage) and msg.name == "code_now" and msg.status != "error":
            await invoke_coder(msg.content, str(workspace), config)
            return {"messages": [AIMessage(content="Done.")]}
    plan = json.loads((workspace / "plan.json").read_text(encoding="utf-8"))
    for step in plan.get("steps", []):
        await invoke_coder(step.get("prompt") or step["goal"], str(workspace), config)
    return {"messages": [AIMessage(content="Done.")]}

builder = StateGraph(ChatState)
builder.add_node("composer_agent", composer_node)
builder.add_node(
    "composer_tools",
    ToolNode(
        [read_project_file, create_step_plan, handoff_to_context_compiler, run_plan, code_now],
        handle_tool_errors=(ToolException,),
    ),
)
builder.add_node("context_subagent", context_c_node)
builder.add_node("context_tools", ToolNode([read_skill_file, read_project_file, write_project_file]))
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
builder.add_conditional_edges(
    "context_subagent",
    has_tool_calls,
    {"context_tools": "context_tools", "END": END},
)
builder.add_edge("context_tools", "context_subagent")
builder.add_edge("coder_agent", END)

graph = builder.compile(checkpointer=MemorySaver())
