from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessageChunk, HumanMessage
from pydantic import BaseModel

from .graph import graph
from .tools import PROJECT_ROOT

NODE_COLORS = {
    "composer_agent": "\033[1;34m",    # blue
    "context_subagent": "\033[1;35m",  # purple
    "coder_agent": "\033[1;36m",       # cyan
}

app = FastAPI(title="test")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_headers=["*"],
    allow_methods=["*"],
)

class ChatRequest(BaseModel):
    message: str
    thread_id: str = "default"
    cwd: str = ""

@app.post("/api/generate")
async def generate(payload: ChatRequest):
    workspace = Path(payload.cwd).expanduser().resolve() if payload.cwd else PROJECT_ROOT
    if not workspace.is_dir():
        raise HTTPException(status_code=400, detail=f"cwd is not a directory: {payload.cwd}")

    config = {"configurable": {"thread_id": payload.thread_id, "cwd": str(workspace)}}

    async def tokens():
        last_node = None
        async for message, metadata in graph.astream(
            {"messages": [HumanMessage(content=payload.message)]},
            config=config,
            stream_mode="messages",
        ):
            # ToolNode messages and tool-call chunks are not user-facing text.
            if isinstance(message, AIMessageChunk) and message.content:
                node = metadata.get("langgraph_node")
                if node != last_node and node in NODE_COLORS:
                    yield f"\n{NODE_COLORS[node]}[{node}]\033[0m\n"
                    last_node = node
                content = message.content if isinstance(message.content, str) else str(message.content)
                yield content

    return StreamingResponse(tokens(), media_type="text/plain")
