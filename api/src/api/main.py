import asyncio
from contextlib import suppress
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessageChunk, HumanMessage
from pydantic import BaseModel

from .graph import graph
from .tools import PROJECT_ROOT

NODE_COLORS = {
    "composer_agent": "\033[38;2;126;239;255m",    # vibrant blue
    "context_subagent": "\033[38;2;216;202;255m",  # vibrant purple
    "coder_agent": "\033[38;2;83;255;117m",       # vibrant green
}
NODE_LABELS = {
    "composer_agent": "composer_node",
    "context_subagent": "context_compiler",
    "coder_agent": "coder_node",
}

HEARTBEAT_SECONDS = 30
HEARTBEAT = "\033[2m·\033[0m"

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
        stream = graph.astream(
            {"messages": [HumanMessage(content=payload.message)]},
            config=config,
            stream_mode=["messages", "custom"],
        ).__aiter__()
        # Keep one pending anext across timeouts so the graph stream is never cancelled by a heartbeat.
        loop = asyncio.get_running_loop()
        last_yield = loop.time()
        pending = asyncio.create_task(anext(stream))
        try:
            while True:
                # Measure silence in bytes sent to the client, not LangGraph events
                # (reasoning/tool-arg chunks have content="" and must still trigger dots).
                remaining = max(0.0, HEARTBEAT_SECONDS - (loop.time() - last_yield))
                done, _ = await asyncio.wait({pending}, timeout=remaining)
                if not done:
                    last_node = None
                    last_yield = loop.time()
                    yield HEARTBEAT
                    continue
                try:
                    mode, data = pending.result()
                except StopAsyncIteration:
                    break
                pending = asyncio.create_task(anext(stream))
                if mode == "custom":
                    if data:
                        last_yield = loop.time()
                        yield f"\n{NODE_COLORS['coder_agent']}\033[2m{data}\033[0m\n"
                    continue
                message, metadata = data
                # ToolNode messages and tool-call chunks are not user-facing text.
                if isinstance(message, AIMessageChunk) and message.content:
                    node = metadata.get("langgraph_node")
                    if node != last_node and node in NODE_COLORS:
                        yield f"\n{NODE_COLORS[node]}[{NODE_LABELS[node]}]\033[0m\n"
                        last_node = node
                    content = message.content if isinstance(message.content, str) else str(message.content)
                    last_yield = loop.time()
                    yield content
        finally:
            if not pending.done():
                pending.cancel()
                with suppress(asyncio.CancelledError):
                    await pending
            await stream.aclose()

    return StreamingResponse(tokens(), media_type="text/plain")
