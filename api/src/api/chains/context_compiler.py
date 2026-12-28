import os

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI

from ..tools import (
    read_project_file,
    read_skill_file,
    write_project_file,
)

load_dotenv()

llm = ChatOpenAI(
    model="deepseek-v4-pro",
    temperature=0.6,
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url=os.environ.get("DEEPSEEK_API_BASE", "https://api.deepseek.com"),
)

context_compiler_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "The current project workspace is {cwd}. Resolve read_project_file "
        "paths relative to it. You compile the steps in plan.json into "
        "condensed, self-contained prompts for a code-writing model. "
        "Read plan.json and only what is needed: relevant parts of specs.md or "
        "agents.md with read_project_file, and index.md plus only the skill "
        "files required by each step with read_skill_file. For each step add a "
        "`prompt` field with everything the coder needs for that step alone: "
        "goal, exact files to create or edit, relevant spec/skill constraints, "
        "names/interfaces it must match, and what other files expect. For "
        "steps that change an existing file, read it first and include its "
        "full current content in the step prompt (the coder cannot read files). "
        "Omit everything else; note missing information inside that step's prompt. "
        "Write the updated plan back with write_project_file(path='plan.json', "
        "content=...). Then reply with a short summary of the steps and ask the "
        "user to confirm proceeding (they may edit plan.json first). "
        "For a handoff question (no plan.json work needed), answer it directly "
        "using the same read tools.",
    ),
    MessagesPlaceholder("messages"),
])

context_compiler_chain = context_compiler_prompt | llm.bind_tools([
    read_skill_file,
    read_project_file,
    write_project_file,
])


async def invoke_context_compiler(messages, cwd):
    return await context_compiler_chain.ainvoke({"messages": messages, "cwd": cwd})
