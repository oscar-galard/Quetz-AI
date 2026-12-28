from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama

from ..tools import write_project_file

llm = ChatOllama(model="qwen3-coder", temperature=0.7)

CODER_SYSTEM = (
    "Workspace root: {workspace}.\n\n"
    "You are a careful programmer. Implement only the given task. "
    "Before calling tools, output one short sentence (under 15 words) saying "
    "which file you will write, then call write_project_file once with the "
    "complete file content. Write real code — never copy specification notes "
    "or placeholder text into the file; an empty file has content=\"\". "
    "Do not review your work afterwards; no long explanations, no commands, "
    "no chain-of-thought. "
    "If you must assume something, put one short comment in code."
)

coder_tools = [write_project_file]
coder_llm = llm.bind_tools(coder_tools)
coder_tools_by_name = {tool.name: tool for tool in coder_tools}


async def invoke_coder(prompt, workspace, config=None):
    messages = [
        SystemMessage(CODER_SYSTEM.format(workspace=workspace)),
        HumanMessage(prompt),
    ]
    reply = await coder_llm.ainvoke(messages, config=config)
    for call in reply.tool_calls:
        tool = coder_tools_by_name.get(call["name"])
        if tool is not None:
            tool.invoke(call["args"], config=config)
    return reply
