import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, ToolMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from api.chains.coder import CODER_SYSTEM, invoke_coder
from api.chains.composer import composser_prompt
from api.chains.context_compiler import context_compiler_prompt
from api.graph import graph
from api.main import HEARTBEAT, NODE_COLORS, app
from api.tools import create_step_plan, read_project_file, read_skill_file, write_project_file


def tool_call(name: str, args: dict, call_id: str):
    return {"name": name, "args": args, "id": call_id, "type": "tool_call"}


class GraphTests(unittest.TestCase):
    def test_prompts_include_workspace(self):
        for prompt in (composser_prompt, context_compiler_prompt):
            rendered = prompt.invoke({"messages": [], "cwd": "/tmp/my-project"})
            self.assertIn("/tmp/my-project", rendered.messages[0].content)
        self.assertIn("/tmp/my-project", CODER_SYSTEM.format(workspace="/tmp/my-project"))
        self.assertIn("write_project_file", CODER_SYSTEM)

    def test_graph_nodes_pass_cwd_to_chains(self):
        async def run():
            composer = AsyncMock(return_value=AIMessage(content="Hello!"))
            with patch("api.graph.invoke_composer", composer):
                await graph.ainvoke(
                    {"messages": [{"role": "user", "content": "hi"}]},
                    config={"configurable": {"thread_id": "cwd", "cwd": "/tmp/workspace"}},
                )
            composer.assert_awaited_once()
            self.assertEqual(composer.await_args.args[1], "/tmp/workspace")

        asyncio.run(run())

    def test_direct_answer_skips_context_subagent(self):
        async def run():
            reply = AIMessage(content="Hello!")
            with patch("api.graph.invoke_composer", new=AsyncMock(return_value=reply)) as composer:
                result = await graph.ainvoke(
                    {"messages": [{"role": "user", "content": "hi"}]},
                    config={"configurable": {"thread_id": "direct"}},
                )
            self.assertEqual(result["messages"][-1].content, "Hello!")
            self.assertEqual(composer.await_count, 1)

        asyncio.run(run())

    def test_handoff_reads_skill_file_and_answers(self):
        async def run():
            composer = AsyncMock(return_value=AIMessage(
                content="",
                tool_calls=[tool_call("handoff_to_context_compiler", {}, "call_1")],
            ))
            context = AsyncMock(side_effect=[
                AIMessage(content="", tool_calls=[tool_call("read_skill_file", {"path": "index.md"}, "call_2")]),
                AIMessage(content="FastAPI and Uvicorn skills apply."),
            ])
            with tempfile.TemporaryDirectory() as tmp:
                (Path(tmp) / "index.md").write_text("Backend skills index", encoding="utf-8")
                with patch("api.tools.SKILLS_ROOT", Path(tmp)), \
                     patch("api.graph.invoke_composer", composer), \
                     patch("api.graph.invoke_context_compiler", context), \
                     patch("api.graph.invoke_coder", new=AsyncMock()) as coder:
                    result = await graph.ainvoke(
                        {"messages": [{"role": "user", "content": "Which skills cover FastAPI?"}]},
                        config={"configurable": {"thread_id": "skills"}},
                    )
            self.assertEqual(result["messages"][-1].content, "FastAPI and Uvicorn skills apply.")
            coder.assert_not_awaited()
            tool_msgs = [m for m in result["messages"] if isinstance(m, ToolMessage)]
            self.assertEqual(len(tool_msgs), 2)
            self.assertIn("Backend skills index", tool_msgs[1].content)
            self.assertEqual(context.await_count, 2)

        asyncio.run(run())

    def test_plan_flow_enriches_then_runs_steps(self):
        async def run():
            steps = [
                {"goal": "Scaffold React TS app", "skills": ["react-ts.md"]},
                {"goal": "Add LangGraph endpoint", "skills": ["langgraph.md"]},
            ]
            composer = AsyncMock(side_effect=[
                AIMessage(content="", tool_calls=[tool_call("create_step_plan", {"steps": steps}, "call_1")]),
                AIMessage(content="", tool_calls=[tool_call("run_plan", {}, "call_5")]),
            ])
            enriched = {
                "steps": [
                    {"goal": steps[0]["goal"], "skills": steps[0]["skills"], "prompt": "Prompt 1"},
                    {"goal": steps[1]["goal"], "skills": steps[1]["skills"], "prompt": "Prompt 2"},
                ]
            }
            context = AsyncMock(side_effect=[
                AIMessage(content="", tool_calls=[
                    tool_call("read_project_file", {"path": "specs.md"}, "call_2"),
                    tool_call("read_skill_file", {"path": "index.md"}, "call_3"),
                ]),
                AIMessage(content="", tool_calls=[
                    tool_call("read_skill_file", {"path": "react-ts.md"}, "call_4"),
                    tool_call("write_project_file", {"path": "plan.json", "content": json.dumps(enriched)}, "call_4b"),
                ]),
                AIMessage(content="2 steps ready. Say proceed to run."),
            ])
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "specs.md").write_text("Spec constraints", encoding="utf-8")
                skills = root / "skills"
                skills.mkdir()
                (skills / "index.md").write_text("Directory Guide", encoding="utf-8")
                (skills / "react-ts.md").write_text("React 19 rules", encoding="utf-8")
                coder = AsyncMock(side_effect=[
                    AIMessage(content="ok 1"),
                    AIMessage(content="ok 2"),
                ])
                with patch("api.tools.SKILLS_ROOT", skills), \
                     patch("api.graph.invoke_composer", composer), \
                     patch("api.graph.invoke_context_compiler", context), \
                     patch("api.graph.invoke_coder", new=coder):
                    result = await graph.ainvoke(
                        {"messages": [{"role": "user", "content": "Build the app per specs.md"}]},
                        config={"configurable": {"thread_id": "plan", "cwd": str(root)}},
                    )
                    self.assertEqual(result["messages"][-1].content, "2 steps ready. Say proceed to run.")
                    result = await graph.ainvoke(
                        {"messages": [{"role": "user", "content": "proceed"}]},
                        config={"configurable": {"thread_id": "plan", "cwd": str(root)}},
                    )
                    saved = json.loads((root / "plan.json").read_text(encoding="utf-8"))
            self.assertEqual(saved, enriched)
            self.assertEqual(result["messages"][-1].content, "Done.")
            self.assertEqual([c.args[0] for c in coder.await_args_list], ["Prompt 1", "Prompt 2"])
            self.assertTrue(all(c.args[1] == str(root) for c in coder.await_args_list))
            self.assertEqual(context.await_count, 3)
            tool_contents = [m.content for m in result["messages"] if isinstance(m, ToolMessage)]
            self.assertIn("Spec constraints", tool_contents)
            self.assertIn("React 19 rules", tool_contents)

        asyncio.run(run())

    def test_create_step_plan_writes_json(self):
        steps = [{"goal": "Simple goal", "skills": []}]
        with tempfile.TemporaryDirectory() as tmp:
            config = {"configurable": {"cwd": tmp}}
            out = create_step_plan.invoke({"steps": steps}, config=config)
            self.assertEqual(json.loads(out), {"steps": steps})
            self.assertEqual(
                json.loads((Path(tmp) / "plan.json").read_text(encoding="utf-8")),
                {"steps": steps},
            )

    def test_read_project_file_stays_in_project_and_hides_secrets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "specs.md").write_text("Project spec", encoding="utf-8")
            (root / ".env").write_text("DEEPSEEK_API_KEY=secret", encoding="utf-8")
            config = {"configurable": {"cwd": str(root)}}
            self.assertIn("Project spec", read_project_file.invoke({"path": "specs.md"}, config=config))
            for bad in ("../chain.py", "/etc/passwd", ".env", ".git/config"):
                self.assertIn("not found", read_project_file.invoke({"path": bad}, config=config))

    def test_read_skill_file_stays_in_skills_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.md").write_text("Directory Guide", encoding="utf-8")
            with patch("api.tools.SKILLS_ROOT", root):
                self.assertIn("Directory Guide", read_skill_file.invoke({"path": "index.md"}))
                for bad in ("../chain.py", "/etc/passwd", ".."):
                    self.assertIn("not found", read_skill_file.invoke({"path": bad}))

    def test_concurrent_graphs_use_their_own_cwd(self):
        async def run():
            async def composer(messages, cwd):
                if any(isinstance(m, ToolMessage) for m in messages):
                    return AIMessage(content="done")
                return AIMessage(content="", tool_calls=[
                    tool_call("read_project_file", {"path": "specs.md"}, "call_1"),
                ])

            with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
                (Path(a) / "specs.md").write_text("WORKSPACE_A_SPEC", encoding="utf-8")
                (Path(b) / "specs.md").write_text("WORKSPACE_B_SPEC", encoding="utf-8")
                with patch("api.graph.invoke_composer", composer):
                    result_a, result_b = await asyncio.gather(
                        graph.ainvoke(
                            {"messages": [{"role": "user", "content": "read specs"}]},
                            config={"configurable": {"thread_id": "a", "cwd": a}},
                        ),
                        graph.ainvoke(
                            {"messages": [{"role": "user", "content": "read specs"}]},
                            config={"configurable": {"thread_id": "b", "cwd": b}},
                        ),
                    )
            tools_a = [m.content for m in result_a["messages"] if isinstance(m, ToolMessage)]
            tools_b = [m.content for m in result_b["messages"] if isinstance(m, ToolMessage)]
            self.assertEqual(tools_a, ["WORKSPACE_A_SPEC"])
            self.assertEqual(tools_b, ["WORKSPACE_B_SPEC"])

        asyncio.run(run())

    def test_generate_endpoint_rejects_non_directory_cwd(self):
        response = TestClient(app).post(
            "/api/generate", json={"message": "hello", "cwd": "/definitely/not/a/dir"}
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("cwd is not a directory", response.json()["detail"])

    def test_generate_endpoint_labels_context_subagent_in_purple(self):
        composer = AsyncMock(return_value=AIMessage(
            content="",
            tool_calls=[tool_call("handoff_to_context_compiler", {}, "call_1")],
        ))
        context_chain = (
            ChatPromptTemplate.from_messages([MessagesPlaceholder("messages")])
            | GenericFakeChatModel(messages=iter(["Compiled prompt"]))
        )
        with patch("api.graph.invoke_composer", composer), \
             patch("api.chains.context_compiler.context_compiler_chain", context_chain):
            with TestClient(app).stream(
                "POST", "/api/generate", json={"message": "hello", "thread_id": "t2"}
            ) as response:
                text = "".join(response.iter_text())
        self.assertIn(f"{NODE_COLORS['context_subagent']}[context_compiler]\033[0m", text)
        self.assertIn("Compiled prompt", text)
        self.assertNotIn("coder_node", text)

    def test_generate_endpoint_streams_tokens(self):
        fake_chain = (
            ChatPromptTemplate.from_messages([MessagesPlaceholder("messages")])
            | GenericFakeChatModel(messages=iter(["Hi there"]))
        )
        with patch("api.chains.composer.composer_chain", fake_chain):
            with TestClient(app).stream(
                "POST", "/api/generate", json={"message": "hello", "thread_id": "t1"}
            ) as response:
                chunks = list(response.iter_text())
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["content-type"], "text/plain; charset=utf-8")
        self.assertEqual(
            "".join(chunks),
            f"\n{NODE_COLORS['composer_agent']}[composer_node]\033[0m\nHi there",
        )
        self.assertGreater(len(chunks), 1)

    def test_code_now_runs_coder_once_without_plan(self):
        async def run():
            composer = AsyncMock(return_value=AIMessage(
                content="",
                tool_calls=[tool_call("code_now", {"path": "hello.py", "prompt": "Create hello.py"}, "call_1")],
            ))
            context = AsyncMock()
            coder = AsyncMock(return_value=AIMessage(content="Wrote hello.py"))
            with tempfile.TemporaryDirectory() as tmp:
                with patch("api.graph.invoke_composer", composer), \
                     patch("api.graph.invoke_context_compiler", context), \
                     patch("api.graph.invoke_coder", coder):
                    result = await graph.ainvoke(
                        {"messages": [{"role": "user", "content": "make a hello world in hello.py"}]},
                        config={"configurable": {"thread_id": "fast", "cwd": tmp}},
                    )
                self.assertFalse((Path(tmp) / "plan.json").exists())
            coder.assert_awaited_once()
            self.assertIn("Create hello.py", coder.await_args.args[0])
            self.assertIn("hello.py", coder.await_args.args[0])
            self.assertEqual(coder.await_args.args[1], str(Path(tmp).resolve()))
            context.assert_not_awaited()
            self.assertEqual(result["messages"][-1].content, "Done.")

        asyncio.run(run())

    def test_code_now_rejects_existing_file_and_returns_to_composer(self):
        async def run():
            composer = AsyncMock(side_effect=[
                AIMessage(content="", tool_calls=[tool_call("code_now", {"path": "main.cpp", "prompt": "Rewrite"}, "call_1")]),
                AIMessage(content="main.cpp already exists; I can plan a rewrite instead."),
            ])
            coder = AsyncMock()
            context = AsyncMock()
            with tempfile.TemporaryDirectory() as tmp:
                main_file = Path(tmp) / "main.cpp"
                main_file.write_text("original content\n", encoding="utf-8")
                with patch("api.graph.invoke_composer", composer), \
                     patch("api.graph.invoke_context_compiler", context), \
                     patch("api.graph.invoke_coder", coder):
                    result = await graph.ainvoke(
                        {"messages": [{"role": "user", "content": "rewrite main.cpp"}]},
                        config={"configurable": {"thread_id": "guard", "cwd": tmp}},
                    )
                self.assertEqual(main_file.read_text(encoding="utf-8"), "original content\n")
            coder.assert_not_awaited()
            self.assertEqual(composer.await_count, 2)
            error_tools = [m for m in result["messages"] if isinstance(m, ToolMessage) and m.name == "code_now"]
            self.assertEqual(len(error_tools), 1)
            self.assertEqual(error_tools[0].status, "error")
            self.assertEqual(result["messages"][-1].content, "main.cpp already exists; I can plan a rewrite instead.")

        asyncio.run(run())

    def test_coder_makes_one_model_call_and_stops_after_writes(self):
        async def run():
            fake_llm = SimpleNamespace(ainvoke=AsyncMock(side_effect=[
                AIMessage(
                    content="Writing out.txt with the greeting.",
                    tool_calls=[
                        tool_call("read_project_file", {"path": "main.cpp"}, "r1"),
                        tool_call("write_project_file", {"path": "out.txt", "content": "hi\n"}, "w1"),
                    ],
                ),
                AIMessage(content="Let me review what I wrote..."),
            ]))
            with tempfile.TemporaryDirectory() as tmp, \
                 patch("api.chains.coder.coder_llm", fake_llm):
                reply = await invoke_coder(
                    "Create out.txt",
                    tmp,
                    config={"configurable": {"cwd": tmp}},
                )
                self.assertEqual((Path(tmp) / "out.txt").read_text(encoding="utf-8"), "hi\n")
            fake_llm.ainvoke.assert_awaited_once()
            self.assertEqual(reply.content, "Writing out.txt with the greeting.")

        asyncio.run(run())

    def test_generate_endpoint_heartbeats_during_silence(self):
        async def slow_stream():
            await asyncio.sleep(0.05)
            yield AIMessageChunk(content="hello"), {"langgraph_node": "coder_agent"}

        fake_graph = SimpleNamespace(astream=lambda *args, **kwargs: slow_stream())
        with patch("api.main.graph", fake_graph), \
             patch("api.main.HEARTBEAT_SECONDS", 0.01):
            with TestClient(app).stream(
                "POST", "/api/generate", json={"message": "hi", "thread_id": "hb"}
            ) as response:
                text = "".join(response.iter_text())
        self.assertIn(HEARTBEAT, text)
        self.assertIn(f"{NODE_COLORS['coder_agent']}[coder_node]\033[0m\nhello", text)


if __name__ == "__main__":
    unittest.main()
