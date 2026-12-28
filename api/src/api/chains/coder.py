from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_ollama import ChatOllama

from ..tools import read_project_file, write_project_file

llm = ChatOllama(model="qwen3-coder", temperature=0.7)

CODER_SYSTEM = (
    "Workspace root: {workspace}.\n\n"
    "You are a careful programmer. Implement only the given step. "
    "Before calling tools, output one short sentence (under 15 words) saying "
    "what you will do, then call the tool. "
    "Use write_project_file to create or edit files in the workspace; use "
    "read_project_file only if you must inspect an existing file. "
    "No long explanations, no commands, no chain-of-thought. "
    "If you must assume something, put one short comment in code."
)

coder_tools = [read_project_file, write_project_file]
coder_llm = llm.bind_tools(coder_tools)
coder_tools_by_name = {tool.name: tool for tool in coder_tools}


async def invoke_coder(prompt, workspace, config=None):
    messages = [
        SystemMessage(CODER_SYSTEM.format(workspace=workspace)),
        HumanMessage(prompt),
    ]
    reply = AIMessage(content="")
    for _ in range(8):
        reply = await coder_llm.ainvoke(messages, config=config)
        messages.append(reply)
        if not getattr(reply, "tool_calls", None):
            return reply
        for call in reply.tool_calls:
            tool = coder_tools_by_name.get(call["name"])
            if tool is None:
                content = f"Unknown tool: {call['name']}"
            else:
                content = tool.invoke(call["args"], config=config)
            messages.append(ToolMessage(content=str(content), tool_call_id=call["id"]))
    return reply
