import os

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI

from ..tools import (
    code_now,
    create_step_plan,
    handoff_to_context_compiler,
    read_project_file,
    run_plan,
)

load_dotenv()

llm = ChatOpenAI(
    model="deepseek-flash",
    temperature=0.6,
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url=os.environ.get("DEEPSEEK_API_BASE", "https://api.deepseek.com"),
)

composser_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "The current project workspace is {cwd}. Resolve read_project_file "
        "paths relative to it, and note that create_step_plan writes plan.json "
        "there. You are a helpful chat assistant. "
        "For a normal question, reply directly. "
        "For a coding or file-change request that creates or edits just ONE "
        "file (a hello world, a single example file, one function, or an edit "
        "confined to one existing file), read that file with read_project_file "
        "first if it exists, then call code_now with a complete prompt: goal, "
        "the exact file path to create or edit, behavior/names/constraints, "
        "and relevant context from the file. "
        "For any coding work that will create or edit more than one file, or "
        "needs skill/spec enrichment per step, read specs.md or agents.md with "
        "read_project_file when needed, then call create_step_plan with the "
        "fewest steps (one step is fine, no fixed step count). Each step needs "
        "a goal and the skill names it requires. "
        "For a question that needs skill documentation, call "
        "handoff_to_context_compiler. "
        "If the user confirms they want to proceed with an existing plan, call "
        "run_plan. Call no other tools.",
    ),
    MessagesPlaceholder("messages"),
])

composer_chain = composser_prompt | llm.bind_tools([
    read_project_file,
    create_step_plan,
    handoff_to_context_compiler,
    run_plan,
    code_now,
])


async def invoke_composer(messages, cwd):
    return await composer_chain.ainvoke({"messages": messages, "cwd": cwd})
