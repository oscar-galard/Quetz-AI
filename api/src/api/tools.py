import json
from pathlib import Path

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import ToolException, tool
from pydantic import BaseModel

SKILLS_ROOT = Path(__file__).parent / "skills"
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _workspace(config: RunnableConfig) -> Path:
    return Path(config.get("configurable", {}).get("cwd", PROJECT_ROOT))


class Step(BaseModel):
    goal: str
    skills: list[str] = []


@tool
def handoff_to_context_compiler() -> str:
    """Hand the user's question to the context compiler for skill-backed answers."""
    return "Handing off to the context compiler."


@tool
def read_skill_file(path: str) -> str:
    """Read a file from the skills knowledge base by its relative path (e.g. index.md)."""
    target = (SKILLS_ROOT / path).resolve()
    if not target.is_relative_to(SKILLS_ROOT.resolve()) or not target.is_file():
        return f"File not found in the skills knowledge base: {path!r}"
    return target.read_text(encoding="utf-8")


@tool
def read_project_file(path: str, config: RunnableConfig) -> str:
    """Read a project-root file by relative path (e.g. specs.md or agents.md)."""
    root = _workspace(config).resolve()
    target = (root / path).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        return f"File not found in the project: {path!r}"
    relative = target.relative_to(root)
    if any(part.startswith(".") for part in relative.parts):
        return f"File not found in the project: {path!r}"
    return target.read_text(encoding="utf-8")


@tool
def create_step_plan(steps: list[Step], config: RunnableConfig) -> str:
    """Decompose coding work into steps saved to plan.json for enrichment and confirmation. Use for multi-file work, existing-file or build-file changes, or non-trivial tasks needing spec/skill enrichment."""
    payload = {"steps": [step.model_dump() for step in steps]}
    (_workspace(config) / "plan.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return json.dumps(payload, indent=2)


@tool
def code_now(path: str, prompt: str, config: RunnableConfig) -> str:
    """Fast path to create ONE brand-new standalone file directly with the coder. Only for new files that do not exist yet and need no changes to any other file."""
    root = _workspace(config).resolve()
    target = (root / path).resolve()
    if not target.is_relative_to(root) or any(part.startswith(".") for part in target.relative_to(root).parts):
        raise ToolException(f"Invalid project path: {path!r}")
    if target.exists():
        raise ToolException(f"File already exists: {path}. Use create_step_plan for changes to existing files.")
    return f"File to create: {path}\n\n{prompt}"


@tool
def run_plan() -> str:
    """Execute the prepared plan.json steps one by one with the coder."""
    return "Running plan."


@tool
def write_project_file(path: str, content: str, config: RunnableConfig) -> str:
    """Write a project file by relative path inside the workspace (e.g. plan.json or src/main.cpp)."""
    root = _workspace(config).resolve()
    target = (root / path).resolve()
    if not target.is_relative_to(root):
        return f"File not found in the project: {path!r}"
    relative = target.relative_to(root)
    if any(part.startswith(".") for part in relative.parts):
        return f"File not found in the project: {path!r}"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Wrote {path}"
