import json
from pathlib import Path

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import ToolException, tool
from pydantic import BaseModel

SKILLS_ROOT = Path(__file__).parent / "skills"
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _workspace(config: RunnableConfig) -> Path:
    return Path(config.get("configurable", {}).get("cwd", PROJECT_ROOT))


def _plan_path(config: RunnableConfig) -> Path:
    return _workspace(config) / ".quetz" / "plan.json"


class Step(BaseModel):
    goal: str
    skills: list[str] = []


@tool
def read_skill_file(path: str) -> str:
    """Read a file from the skills knowledge base by its relative path (e.g. index.md)."""
    target = (SKILLS_ROOT / path).resolve()
    if not target.is_relative_to(SKILLS_ROOT.resolve()) or not target.is_file():
        return f"File not found in the skills knowledge base: {path!r}"
    return target.read_text(encoding="utf-8")


@tool
def write_skill_file(path: str, content: str) -> str:
    """Create or update a skill wiki page by relative path (e.g. backend/fastapi.md). Use to keep the wiki current."""
    root = SKILLS_ROOT.resolve()
    target = (SKILLS_ROOT / path).resolve()
    if not target.is_relative_to(root) or target == root:
        raise ToolException(f"Invalid skill path: {path!r}")
    relative = target.relative_to(root)
    if any(part.startswith(".") for part in relative.parts):
        raise ToolException(f"Invalid skill path: {path!r}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Wrote {relative.as_posix()}"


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
    """Save a draft list of coding steps (goal, optional skills) to .quetz/plan.json so the context compiler can build a unified plan."""
    payload = {"steps": [step.model_dump() for step in steps]}
    plan_path = _plan_path(config)
    plan_path.parent.mkdir(parents=True, exist_ok=True)
    plan_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return json.dumps(payload, indent=2)


class CompiledStep(BaseModel):
    path: str
    goal: str
    prompt: str
    skills: list[str] = []


@tool
def save_compiled_plan(steps: list[CompiledStep], config: RunnableConfig) -> str:
    """Save the compiled one-file-per-step plan to .quetz/plan.json; each step writes one unique file from a non-empty spec prompt."""
    root = _workspace(config).resolve()
    plan_path = _plan_path(config).resolve()
    if not steps:
        raise ToolException("Plan needs at least one step and every step must have a non-empty prompt and path.")
    seen = set()
    for s in steps:
        if not s.path.strip() or not s.prompt.strip():
            raise ToolException(f"Every step must have a non-empty prompt and path (failed on {s.path!r}).")
        target = (root / s.path.strip()).resolve()
        if (
            Path(s.path).is_absolute()
            or not target.is_relative_to(root)
            or target == plan_path
            or any(p.startswith(".") for p in target.relative_to(root).parts)
        ):
            raise ToolException(f"Invalid project file path for a step: {s.path!r}. Use a normal relative file path, never .quetz/plan.json or dot-files.")
        norm = target.relative_to(root).as_posix()
        if norm in seen:
            raise ToolException(f"Duplicate file path {norm!r}: each file must be written by exactly one step.")
        seen.add(norm)
    payload = {"steps": [step.model_dump() for step in steps]}
    plan_path.parent.mkdir(parents=True, exist_ok=True)
    plan_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return f"Saved {len(steps)} compiled file steps to .quetz/plan.json."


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
    """Execute the prepared .quetz/plan.json steps one by one with the coder."""
    return "Running plan."


@tool
def write_project_file(path: str, content: str, config: RunnableConfig) -> str:
    """Write a project file by relative path inside the workspace (e.g. src/main.cpp)."""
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
