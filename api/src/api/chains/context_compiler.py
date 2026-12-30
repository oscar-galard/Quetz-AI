import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.tools import ToolException
from langchain_openai import ChatOpenAI

from ..tools import (
    read_project_file,
    read_skill_file,
    save_compiled_plan,
)

load_dotenv()

llm = ChatOpenAI(
    model="deepseek-v4-pro",
    temperature=0.3,
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url=os.environ.get("DEEPSEEK_API_BASE", "https://api.deepseek.com"),
)

context_compiler_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "The current project workspace is {cwd}. Resolve read_project_file "
        "paths relative to it, and use read_skill_file for the skills "
        "knowledge base. You are the software architect and context compiler. "
        "You design ONE unified system and turn a draft plan into ONE STEP "
        "PER FILE with self-contained SPECIFICATION prompts. You never write "
        "source code. Before calling read tools, output one short sentence "
        "(under 15 words) saying what you are checking.\n\n"
        "GOLDEN RULE — SPECIFY, NEVER CODE:\n"
        "NEVER put file source code, function/method bodies, class bodies, "
        "or '--- path (exact content) ---' code blocks inside a step prompt "
        "or in your final reply. Do not paste whole skill files either. "
        "Describe behavior in plain English and give compact CONTRACTS "
        "(signatures and field lists, one line each, NOT implementations). "
        "The coder model is a real programmer: your job is to specify "
        "precisely what to build so all files fit together, not to write it "
        "for them.\n"
        "Example of GOOD prompt content (no function bodies):\n"
        "  Target file: app/models.py (write this one file only, in one "
        "write_project_file call).\n"
        "  Define Pydantic v2 BaseModel classes:\n"
        "  - SubscriberCreate: email: str, name: str, subscribed: bool = True\n"
        "  - SubscriberUpdate: name: str | None = None, subscribed: bool | None = None\n"
        "  - Subscriber: id: int, email: str, name: str, subscribed: bool, created_at: str (ISO-8601 UTC string)\n"
        "  Import only from pydantic. No other classes or endpoints.\n\n"
        "Who runs your prompts: a local coder model that sees ONLY ONE step "
        "prompt at a time with fresh memory, has NO read tools and cannot run "
        "commands, and writes ONE file per step by calling "
        "write_project_file(path, content) ONCE with the complete file "
        "content (overwriting the whole file). It never sees .quetz/plan.json, other "
        "steps, this conversation, or step numbers.\n\n"
        "Work in three phases:\n"
        "1. UNDERSTAND. Batch independent reads in one turn. Read "
        "read_skill_file('index.md') to see which skills exist, plus "
        "specs.md / agents.md and existing project files that steps will "
        "modify or whose imports/conventions they must match, and only "
        "skill files relevant to the work. Read composer notes below: if "
        "composer already checked that a file (e.g. specs.md, pyproject.toml) "
        "does not exist, do NOT re-read it. Ignore draft skill names not in "
        "index.md. Do not read unrelated files.\n"
        "2. UNIFY (one shared blueprint in your head — do not dump code). "
        "Decide one architecture for the whole request: exact file tree and "
        "which single step owns each file (one step = one file = unique "
        "path, never two steps writing the same file, never two competing "
        "entry points like root main.py and app/main.py unless asked); one "
        "composition root (e.g. app/main.py creates the one FastAPI app and "
        "includes routers — routers and services never create another "
        "FastAPI app); exact module paths, class names and fields, function "
        "signatures, router names and prefixes, endpoint URLs, HTTP methods, "
        "path-param types and status codes (identical in implementation "
        "steps and test steps); exact locations of shared objects "
        "(app.state.store, get_store dependency, build_graph(store, llm=None)) "
        "and exact symbol paths tests patch or fakes they inject; and pinned "
        "import paths/call patterns from skills for external packages. "
        "Prefer a small file tree (skip optional boilerplate files unless "
        "needed) so there are fewer steps.\n"
        "3. COMPRESS into one prompt per file. You may reorder, merge, split, "
        "or rewrite the draft steps into one step per file, ordered "
        "foundations-first (models/config -> store/graph -> routers/main -> "
        "tests/docs). Each step has:\n"
        "- path: the single relative file path this step writes (never "
        ".quetz/plan.json, no dot-files).\n"
        "- goal: one-line goal of this file.\n"
        "- skills: only real skill filenames from index.md that informed "
        "this step ([] if none).\n"
        "- prompt: self-contained spec containing ONLY what this one file "
        "needs:\n"
        "  a) Target file path and instruction to write ONLY this file with "
        "ONE write_project_file call with complete content. If the file is "
        "meant to be empty, say exactly: pass content=\"\" (zero bytes — do "
        "not write any words or comments).\n"
        "  b) Plain-English responsibility and behavior of the module "
        "(edge cases, error handling, status codes, ordering rules like "
        "static path routes declared before parameterized path-param routes).\n"
        "  c) Exact contract it must expose: exported names, class names and "
        "base classes, field names/types/defaults, method/function "
        "signatures, route prefixes/URLs/methods/status codes.\n"
        "  d) Exact upstream interfaces it imports from other steps: literal "
        "module paths and exact signatures/fields (never say 'step 1', "
        "'previous step', or 'the planned model').\n"
        "  e) For test files: exact fixtures/fakes behavior described in "
        "words (what bind_tools/invoke return, first call tool_call args, "
        "second call content), exact mock target paths, and exact "
        "requests/status codes/assertions — still NO test source code.\n"
        "  f) Only the distilled library API facts from skills relevant to "
        "THIS file (short bullets, never whole skill files).\n"
        "  g) ONLY when modifying an EXISTING file: include its full current "
        "content under 'Existing content to rewrite (input context):' plus "
        "exact changes to apply, because overwrite is whole-file. This is "
        "the only case where existing code may appear in a prompt.\n\n"
        "Save ALL final steps in one save_compiled_plan call. Only AFTER "
        "save_compiled_plan succeeds, reply with a short summary (under 250 "
        "words, no full code blocks): the shared architecture in 3-5 bullets, "
        "the ordered list of files to be written, and ask the user to reply "
        "'proceed' to run (or review/edit .quetz/plan.json first).",
    ),
    MessagesPlaceholder("messages"),
])

context_tools = [read_project_file, read_skill_file, save_compiled_plan]
context_tools_by_name = {tool.name: tool for tool in context_tools}
context_compiler_chain = context_compiler_prompt | llm.bind_tools(context_tools)

MAX_COMPILER_TURNS = 12


async def invoke_context_compiler(messages, cwd, config=None):
    plan_path = Path(cwd) / ".quetz" / "plan.json"
    draft = plan_path.read_text(encoding="utf-8") if plan_path.is_file() else '{"steps": []}'
    user_text = "\n\n".join(
        m.content if isinstance(m.content, str) else str(m.content)
        for m in messages if isinstance(m, HumanMessage)
    ).strip() or "See the draft plan."

    composer_notes = ""
    for m in reversed(messages):
        if isinstance(m, AIMessage) and isinstance(m.content, str) and m.content.strip():
            composer_notes = m.content.strip()[-1500:]
            break

    local = [
        HumanMessage(
            f"User request:\n{user_text}\n\n"
            f"Composer notes (context from technical lead; do not re-check files it says are absent):\n"
            f"{composer_notes or '(none)'}\n\n"
            f"Draft .quetz/plan.json:\n{draft}\n\n"
            "Understand the workspace, design one unified architecture, divide "
            "it into one step per file with SPECIFICATION prompts (no source "
            "code), and save them with save_compiled_plan."
        )
    ]
    saved = False
    reply = AIMessage(content="")
    for _ in range(MAX_COMPILER_TURNS):
        reply = await context_compiler_chain.ainvoke(
            {"messages": local, "cwd": cwd},
            config=config,
        )
        local.append(reply)
        if reply.tool_calls:
            for call in reply.tool_calls:
                tool = context_tools_by_name.get(call["name"])
                if tool is None:
                    content = f"Unknown tool: {call['name']}"
                else:
                    try:
                        content = tool.invoke(call["args"], config=config)
                        if call["name"] == "save_compiled_plan":
                            saved = True
                    except (ToolException, ValueError) as exc:
                        content = str(exc)
                local.append(ToolMessage(
                    content=str(content),
                    tool_call_id=call["id"],
                    name=call["name"],
                ))
            continue
        if saved:
            return reply
        local.append(HumanMessage(
            "You have not saved the compiled plan yet. Call save_compiled_plan "
            "with one file path and a non-empty spec prompt (no source code) "
            "for every file before summarizing."
        ))
    return reply if saved else AIMessage(
        content="Could not finish compiling .quetz/plan.json. Please retry or narrow the request."
    )
