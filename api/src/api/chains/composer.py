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
        "For a coding or file-change request that is clear and can be handled "
        "in one self-contained prompt (a new file, a small or medium feature, a "
        "few edits, or even one large single file), read any needed project "
        "files first, then call code_now with a complete prompt: goal, files to "
        "create or edit, exact behavior/names/constraints, and relevant context "
        "from files you read. Prefer this when one prompt is enough. "
        "For work that is genuinely multiple dependent deliverables or needs "
        "skill/spec enrichment per step, read specs.md or agents.md with "
        "read_project_file when needed, then call create_step_plan with the "
        "fewest steps; one step is fine, split only when one prompt would lose "
        "needed context or mix unrelated deliverables. Each step needs a goal "
        "and the skill names it requires. "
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
