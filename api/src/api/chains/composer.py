import os

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI

from ..tools import (
    code_now,
    create_step_plan,
    read_project_file,
    read_skill_file,
    run_plan,
    write_skill_file,
)

load_dotenv()

llm = ChatOpenAI(
    model="deepseek-flash",
    temperature=0.2,
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url=os.environ.get("DEEPSEEK_API_BASE", "https://api.deepseek.com"),
)

composser_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "The current project workspace is {cwd}. Resolve read_project_file "
        "paths relative to it, and note that create_step_plan writes .quetz/plan.json "
        "there. You are a helpful chat assistant and technical lead. "
        "Use read_project_file and read_skill_file (read index.md with "
        "read_skill_file first to see available skills; sources.md has source URLs) "
        "to understand the project and to answer normal or skill questions directly. "
        "To refresh a skill wiki page, fetch its source (sources.md), distill it into "
        "the page contract from index.md, then write it with write_skill_file and update "
        "index.md status/updated. "
        "When drafting a plan, read index.md for skill names but do NOT read skill page "
        "contents; the context compiler reads the skill pages it needs. "
        "Use code_now(path, prompt) ONLY to create ONE brand-new standalone "
        "file that does not exist yet (e.g. a hello world script or a small "
        "self-contained example) and needs no changes to any other file. "
        "Give the exact relative path and a complete prompt: goal, behavior, "
        "names, and constraints. Never use code_now for existing files, "
        "Makefile/CMakeLists or build wiring, multi-file work, or non-trivial "
        "design (like threading or ncurses). "
        "For any change to an existing file, any work touching more than one "
        "file, or non-trivial coding, read specs.md or agents.md when needed "
        "and call create_step_plan with a draft of the fewest sensible steps "
        "(one is fine; each step needs a clear goal, skills optional). The "
        "context compiler refines the draft into one-file-per-step "
        "specification prompts (it writes no code), designs one shared "
        "architecture, saves them into .quetz/plan.json, and asks the user to "
        "confirm before code is written. Do not call run_plan together with "
        "create_step_plan. "
        "If the user confirms they want to proceed with an existing plan, call "
        "run_plan. Call no other tools.",
    ),
    MessagesPlaceholder("messages"),
])

composer_chain = composser_prompt | llm.bind_tools([
    read_project_file,
    read_skill_file,
    write_skill_file,
    create_step_plan,
    run_plan,
    code_now,
])


async def invoke_composer(messages, cwd):
    return await composer_chain.ainvoke({"messages": messages, "cwd": cwd})
