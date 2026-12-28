import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.tools import ToolException

from api.chains.coder import CODER_SYSTEM, invoke_coder
from api.chains.composer import composser_prompt
from api.chains.context_compiler import context_compiler_prompt, invoke_context_compiler
from api.graph import graph
from api.main import HEARTBEAT, NODE_COLORS, app
from api.tools import (
    create_step_plan,
    read_project_file,
    read_skill_file,
    save_compiled_plan,
    write_project_file,
)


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

    def test_composer_reads_skill_file_and_answers_without_context_compiler(self):
        async def run():
            composer = AsyncMock(side_effect=[
                AIMessage(content="", tool_calls=[tool_call("read_skill_file", {"path": "index.md"}, "call_1")]),
                AIMessage(content="LangGraph and LangChain skills apply."),
            ])
            context = AsyncMock()
            with tempfile.TemporaryDirectory() as tmp:
                skills = Path(tmp) / "skills"
                skills.mkdir()
                (skills / "index.md").write_text("Backend skills index", encoding="utf-8")
                with patch("api.tools.SKILLS_ROOT", skills), \
                     patch("api.graph.invoke_composer", composer), \
                     patch("api.graph.invoke_context_compiler", context), \
                     patch("api.graph.invoke_coder", new=AsyncMock()) as coder:
                    result = await graph.ainvoke(
                        {"messages": [{"role": "user", "content": "Which skills cover LangGraph?"}]},
                        config={"configurable": {"thread_id": "skills", "cwd": tmp}},
                    )
            self.assertEqual(result["messages"][-1].content, "LangGraph and LangChain skills apply.")
            coder.assert_not_awaited()
            context.assert_not_awaited()
            tool_msgs = [m for m in result["messages"] if isinstance(m, ToolMessage)]
            self.assertEqual(len(tool_msgs), 1)
            self.assertIn("Backend skills index", tool_msgs[0].content)
            self.assertEqual(composer.await_count, 2)

        asyncio.run(run())

    def test_plan_flow_enriches_then_runs_steps(self):
        async def run():
            steps = [{"goal": "Scaffold React TS app"}, {"goal": "Add LangGraph endpoint"}]
            composer = AsyncMock(side_effect=[
                AIMessage(content="", tool_calls=[tool_call("create_step_plan", {"steps": steps}, "call_1")]),
                AIMessage(content="", tool_calls=[tool_call("run_plan", {}, "call_5")]),
            ])
            enriched = {
                "steps": [
                    {"path": "app/models.py", "goal": steps[0]["goal"], "prompt": "Prompt 1", "skills": ["react-ts.md"]},
                    {"path": "app/main.py", "goal": steps[1]["goal"], "prompt": "Prompt 2", "skills": ["langgraph.md"]},
                ]
            }

            def save_and_reply(messages, cwd, config=None):
                (Path(cwd) / "plan.json").write_text(json.dumps(enriched), encoding="utf-8")
                return AIMessage(content="2 unified steps ready. Say proceed to run.")

            async def fake_coder(prompt, cwd, config=None):
                rel = {"Prompt 1": "app/models.py", "Prompt 2": "app/main.py"}[prompt]
                target = Path(cwd) / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("# written\n", encoding="utf-8")
                return AIMessage(content="ok")

            context = AsyncMock(side_effect=save_and_reply)
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                coder = AsyncMock(side_effect=fake_coder)
                with patch("api.graph.invoke_composer", composer), \
                     patch("api.graph.invoke_context_compiler", context), \
                     patch("api.graph.invoke_coder", new=coder):
                    result = await graph.ainvoke(
                        {"messages": [{"role": "user", "content": "Build the app per specs.md"}]},
                        config={"configurable": {"thread_id": "plan", "cwd": str(root)}},
                    )
                    self.assertEqual(result["messages"][-1].content, "2 unified steps ready. Say proceed to run.")
                    coder.assert_not_awaited()
                    result = await graph.ainvoke(
                        {"messages": [{"role": "user", "content": "proceed"}]},
                        config={"configurable": {"thread_id": "plan", "cwd": str(root)}},
                    )
                    saved = json.loads((root / "plan.json").read_text(encoding="utf-8"))
            self.assertEqual(saved, enriched)
            self.assertIn("Wrote 2 files: app/models.py, app/main.py", result["messages"][-1].content)
            self.assertEqual([c.args[0] for c in coder.await_args_list], ["Prompt 1", "Prompt 2"])
            self.assertTrue(all(c.args[1] == str(root) for c in coder.await_args_list))
            context.assert_awaited_once()

        asyncio.run(run())

    def test_run_plan_on_uncompiled_plan_routes_to_context_compiler(self):
        async def run():
            composer = AsyncMock(return_value=AIMessage(
                content="", tool_calls=[tool_call("run_plan", {}, "call_1")]
            ))

            def compile_plan(messages, cwd, config=None):
                (Path(cwd) / "plan.json").write_text(
                    json.dumps({"steps": [{"path": "a.py", "goal": "raw goal", "prompt": "compiled prompt"}]}),
                    encoding="utf-8",
                )
                return AIMessage(content="Compiled unified plan. Say proceed to run.")

            context = AsyncMock(side_effect=compile_plan)
            coder = AsyncMock()
            with tempfile.TemporaryDirectory() as tmp:
                (Path(tmp) / "plan.json").write_text(
                    json.dumps({"steps": [{"goal": "raw goal"}]}), encoding="utf-8"
                )
                with patch("api.graph.invoke_composer", composer), \
                     patch("api.graph.invoke_context_compiler", context), \
                     patch("api.graph.invoke_coder", coder):
                    result = await graph.ainvoke(
                        {"messages": [{"role": "user", "content": "proceed"}]},
                        config={"configurable": {"thread_id": "uncompiled", "cwd": tmp}},
                    )
            coder.assert_not_awaited()
            context.assert_awaited_once()
            self.assertEqual(result["messages"][-1].content, "Compiled unified plan. Say proceed to run.")

        asyncio.run(run())

    def test_context_compiler_nudges_validates_and_keeps_reads_local(self):
        async def run():
            replies = iter([
                AIMessage(content="Let me just summarize the draft without saving."),
                AIMessage(content="", tool_calls=[
                    tool_call("read_project_file", {"path": "specs.md"}, "r1"),
                    tool_call("save_compiled_plan", {
                        "steps": [{"path": "app/main.py", "goal": "g", "prompt": ""}]
                    }, "bad_save"),
                ]),
                AIMessage(content="Still chatting without a valid save."),
                AIMessage(content="", tool_calls=[
                    tool_call("save_compiled_plan", {
                        "steps": [{
                            "path": "app/main.py",
                            "goal": "g",
                            "prompt": "Target file: app/main.py. Define create_app(store=None) -> FastAPI mounting routers.",
                        }]
                    }, "good_save"),
                ]),
                AIMessage(content="Unified architecture ready — proceed?"),
            ])
            snapshots = []

            async def fake_ainvoke(payload, config=None):
                snapshots.append(list(payload["messages"]))
                return next(replies)

            fake_chain = SimpleNamespace(ainvoke=fake_ainvoke)
            input_messages = [
                AIMessage(content="Checked workspace: specs.md exists, pyproject.toml absent."),
                HumanMessage(content="Build a newsletter API"),
            ]
            with tempfile.TemporaryDirectory() as tmp:
                (Path(tmp) / "specs.md").write_text("SPEC_DETAILS", encoding="utf-8")
                with patch("api.chains.context_compiler.context_compiler_chain", fake_chain):
                    reply = await invoke_context_compiler(
                        input_messages,
                        tmp,
                        config={"configurable": {"cwd": tmp}},
                    )
                saved = json.loads((Path(tmp) / "plan.json").read_text(encoding="utf-8"))

            self.assertEqual(reply.content, "Unified architecture ready — proceed?")
            self.assertEqual(len(snapshots), 5)
            self.assertEqual(len(input_messages), 2)
            self.assertFalse(any(isinstance(m, ToolMessage) for m in input_messages))

            first_msgs = snapshots[0]
            self.assertEqual(len(first_msgs), 1)
            self.assertIn("Build a newsletter API", first_msgs[0].content)
            self.assertIn("pyproject.toml absent", first_msgs[0].content)
            self.assertNotIn("SPEC_DETAILS", first_msgs[0].content)

            self.assertIn("not saved the compiled plan", snapshots[1][-1].content)

            contents = [str(m.content) for m in snapshots[3] if isinstance(m, ToolMessage)]
            self.assertTrue(any("SPEC_DETAILS" in c for c in contents))
            self.assertTrue(any("non-empty prompt" in c for c in contents))

            self.assertEqual(saved["steps"][0]["path"], "app/main.py")

        asyncio.run(run())

    def test_save_compiled_plan_rejects_duplicate_and_unsafe_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = {"configurable": {"cwd": tmp}}
            with self.assertRaises(ToolException):
                save_compiled_plan.invoke({"steps": [
                    {"path": "app/a.py", "goal": "a", "prompt": "spec a"},
                    {"path": "app/a.py", "goal": "a2", "prompt": "spec a again"},
                ]}, config=config)
            for bad in ("plan.json", ".env", "../x.py"):
                with self.assertRaises(ToolException):
                    save_compiled_plan.invoke({"steps": [{"path": bad, "goal": "g", "prompt": "p"}]}, config=config)
            self.assertFalse((Path(tmp) / "plan.json").exists())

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
            tool_calls=[tool_call("create_step_plan", {"steps": [{"goal": "g"}]}, "call_1")],
        ))
        fake_llm = GenericFakeChatModel(messages=iter([
            AIMessage(content="", additional_kwargs={"tool_calls": [{
                "id": "s1",
                "type": "function",
                "function": {
                    "name": "save_compiled_plan",
                    "arguments": json.dumps({"steps": [{"path": "g.py", "goal": "g", "prompt": "do g"}]}),
                },
            }]}),
            "Compiled prompt",
        ]))
        context_chain = ChatPromptTemplate.from_messages([MessagesPlaceholder("messages")]) | fake_llm
        with tempfile.TemporaryDirectory() as tmp, \
             patch("api.graph.invoke_composer", composer), \
             patch("api.chains.context_compiler.context_compiler_chain", context_chain):
            with TestClient(app).stream(
                "POST", "/api/generate",
                json={"message": "build it", "thread_id": "t2", "cwd": tmp},
            ) as response:
                text = "".join(response.iter_text())
            saved = json.loads((Path(tmp) / "plan.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["steps"][0]["prompt"], "do g")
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
            yield "messages", (AIMessageChunk(content="hello"), {"langgraph_node": "coder_agent"})

        fake_graph = SimpleNamespace(astream=lambda *args, **kwargs: slow_stream())
        with patch("api.main.graph", fake_graph), \
             patch("api.main.HEARTBEAT_SECONDS", 0.01):
            with TestClient(app).stream(
                "POST", "/api/generate", json={"message": "hi", "thread_id": "hb"}
            ) as response:
                text = "".join(response.iter_text())
        self.assertIn(HEARTBEAT, text)
        self.assertIn(f"{NODE_COLORS['coder_agent']}[coder_node]\033[0m\nhello", text)

    def test_generate_endpoint_heartbeats_during_empty_tool_arg_chunks(self):
        async def fake_stream():
            # Continuous reasoning/tool-arg chunks with content="" keep LangGraph busy
            # while sending zero bytes to curl for longer than HEARTBEAT_SECONDS.
            for _ in range(25):
                await asyncio.sleep(0.004)
                yield "messages", (AIMessageChunk(content="", additional_kwargs={"reasoning_content": "t"}), {"langgraph_node": "context_subagent"})
            yield "messages", (AIMessageChunk(content="summary"), {"langgraph_node": "context_subagent"})

        fake_graph = SimpleNamespace(astream=lambda *args, **kwargs: fake_stream())
        with patch("api.main.graph", fake_graph), \
             patch("api.main.HEARTBEAT_SECONDS", 0.015):
            with TestClient(app).stream(
                "POST", "/api/generate", json={"message": "hi", "thread_id": "hb2"}
            ) as response:
                text = "".join(response.iter_text())
        self.assertIn(HEARTBEAT, text)
        self.assertIn("summary", text)

    def test_run_plan_streams_per_file_progress_and_flags_missing_files(self):
        async def fake_coder(prompt, workspace, config=None):
            if prompt == "Prompt A":
                write_project_file.invoke({"path": "app/a.py", "content": "x = 1\n"}, config=config)
                return AIMessage(content="Writing app/a.py.")
            return AIMessage(
                content="Trying app/b.py.",
                invalid_tool_calls=[{
                    "name": "write_project_file",
                    "args": "{broken",
                    "error": "malformed json",
                    "id": "bad1",
                    "type": "invalid_tool_call",
                }],
            )

        composer = AsyncMock(return_value=AIMessage(
            content="", tool_calls=[tool_call("run_plan", {}, "call_1")]
        ))
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "plan.json").write_text(json.dumps({
                "steps": [
                    {"path": "app/a.py", "goal": "a", "prompt": "Prompt A"},
                    {"path": "app/b.py", "goal": "b", "prompt": "Prompt B"},
                ]
            }), encoding="utf-8")
            with patch("api.graph.invoke_composer", composer), \
                 patch("api.graph.invoke_coder", fake_coder):
                with TestClient(app).stream(
                    "POST", "/api/generate",
                    json={"message": "proceed", "thread_id": "progress", "cwd": tmp},
                ) as response:
                    text = "".join(response.iter_text())
        self.assertIn("✓ wrote app/a.py", text)
        self.assertIn("⚠ app/b.py: file was not written", text)
        self.assertIn("invalid tool call", text)


if __name__ == "__main__":
    unittest.main()
