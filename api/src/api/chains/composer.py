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
    temperature=0.2,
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
        "Use code_now(path, prompt) ONLY to create ONE brand-new standalone "
        "file that does not exist yet (e.g. a hello world script or a small "
        "self-contained example) and needs no changes to any other file. "
        "Give the exact relative path and a complete prompt: goal, behavior, "
        "names, and constraints. Never use code_now for existing files, "
        "Makefile/CMakeLists or build wiring, multi-file work, or non-trivial "
        "design (like threading or ncurses). "
        "For any change to an existing file, any work touching more than one "
        "file, or non-trivial coding that benefits from spec/skill enrichment, "
        "read specs.md or agents.md with read_project_file when needed, then "
        "call create_step_plan with the fewest steps (one step is fine, no "
        "fixed step count). Each step needs a goal and the skill names it "
        "requires. The context compiler reads existing files and prepares "
        "full self-contained prompts; the user reviews plan.json and confirms "
        "before code is written. "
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
