"""Offline tests. Run uv run --no-project python -m unittest discover -s scripts."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import delegate as d


class Tests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        home = patch.object(Path, "home", return_value=self.home)
        home.start()
        self.addCleanup(home.stop)
        (self.home / ".codex").mkdir()

    def test_metrics(self):
        d.record([{"provider": "agy", "seconds": 5, "result": {"summary": "private"}}])
        path = self.home / ".local/state/agent-relay/usage.jsonl"
        self.assertFalse(path.stat().st_mode & 0o077)
        self.assertNotIn("private", path.read_text())
        self.assertEqual(json.loads(path.read_text())["seconds"], 5)

    def test_stream_input(self):
        with patch.object(d, "invoke", return_value={}) as call:
            d.request("agy", "sample-a", ".", 10)
            args, _, _, text = call.call_args.args
            self.assertEqual(json.loads(text)["message"]["content"], "sample-a")
            self.assertNotIn("sample-a", str(args))
            settings = json.loads(args[args.index("--settings") + 1])
            self.assertFalse(settings["useG1Credits"])
            self.assertIn("command(*)", settings["permissions"]["deny"])
        program = (
            """print('{"event":"init"}');print('{"event":"result","result":{"status":"SUCCESS"}}')"""
        )
        self.assertEqual(
            d.invoke([sys.executable, "-c", program], self.home, 3, "input")["status"], "SUCCESS"
        )

    def test_split_and_scope(self):
        tasks = d.briefs("split", b'{"grok":"sample-a","agy":"sample-b"}')
        self.assertIn("sample-a", tasks["grok"])
        self.assertNotIn("sample-a", tasks["agy"])
        self.assertIn("sample-b", tasks["agy"])
        for text in tasks.values():
            self.assertIn("禁止工具", text)
            self.assertNotIn("private", text)
        self.assertEqual(len(d.briefs("both", b"sample")), 2)

    def test_reject_before_dispatch(self):
        for payload in (b"", b"api_key = placeholder", b"a" * (d.MAX_INPUT + 1), b"a\0b"):
            with self.assertRaises(d.Rejected):
                d.briefs("both", payload)
        with self.assertRaises(d.Rejected):
            d.briefs("split", b'{"grok":"sample-a"}')

    def test_usage(self):
        buckets = [
            {"id": "gemini-weekly", "remaining_fraction": 0.61},
            {"id": "gemini-5h", "remaining_fraction": 0.35},
            {"id": "3p-weekly", "remaining_fraction": 0},
        ]
        with patch.object(
            d,
            "invoke",
            return_value={"status": "SUCCESS", "command": {"data": {"groups": [{"buckets": buckets}]}}},
        ):
            self.assertEqual(d.quota("agy", "."), {"weekly": 61, "5h": 35})
        with patch.object(
            d,
            "invoke",
            return_value={
                "status": "ok",
                "period": "weekly",
                "plan": "Premium",
                "usedPercent": 25,
                "payAsYouGo": {"usedCents": 0},
            },
        ):
            self.assertEqual(d.quota("grok", ".")["weekly"], 75)

    def test_quota_blocks_requests(self):
        for quota in ({"weekly": 90, "5h": 1}, {"weekly": 10}, {"weekly": 90, "paid_cents": 1}):
            with patch.object(d, "quota", return_value=quota), patch.object(d, "request") as call:
                self.assertEqual(d.dispatch(("grok", "test"), 1)["status"], "takeover")
                call.assert_not_called()
        with patch.object(d, "invoke", return_value={}) as call:
            self.assertEqual(d.dispatch(("agy", "test"), 1)["status"], "takeover")
            self.assertEqual(call.call_count, 1)

    def test_results(self):
        value = {"summary": "correct", "evidence": ["L5"], "unknowns": []}
        self.assertEqual(d.answer("agy", {"status": "SUCCESS", "structured_output": value}), value)
        self.assertEqual(d.answer("grok", {"is_error": False, "result": json.dumps(value)}), value)
        for bad in (
            {},
            dict(value, extra=1),
            dict(value, evidence="no"),
            dict(value, summary="a" * 2100),
        ):
            with self.assertRaises(d.Rejected):
                d.answer("agy", {"status": "SUCCESS", "structured_output": bad})

    def test_timeout(self):
        with tempfile.TemporaryDirectory() as cwd, self.assertRaisesRegex(d.Rejected, "timeout"):
            d.invoke([sys.executable, "-c", "import time; time.sleep(10)"], cwd, 0.1)

    def test_failed_postcheck_preserves_result(self):
        with (
            patch.object(d, "quota", side_effect=[{"weekly": 99}, OSError()]),
            patch.object(
                d,
                "request",
                return_value={
                    "is_error": False,
                    "result": '{"summary":"ok","evidence":[],"unknowns":[]}',
                },
            ),
        ):
            report = d.dispatch(("grok", "test"), 1)
            self.assertEqual(report["warning"], "post_quota_unavailable")
            self.assertEqual(report["status"], "ok")

    def test_workspace_requires_single_agent_and_scoped_directory(self):
        for target, directory in (("both", self.home / ".codex"), ("split", self.home / ".codex"),
                                  ("agy", self.home), ("grok", Path("/")), ("agy", self.home / "absent")):
            with self.assertRaises(d.Rejected):
                d.briefs(target, b"task", directory)

    def test_workspace_execution(self):
        workspace = self.home / ".codex"
        for name in d.MODELS:
            prompt = d.briefs(name, b"edit file", workspace)[name]
            self.assertIn("在指定工作目录", prompt)
            self.assertNotIn("禁止工具", prompt)
            with patch.object(d, "invoke", return_value={}) as call:
                d.request(name, prompt, self.home, 60, workspace)
                args, cwd, *_ = call.call_args.args
                self.assertEqual(cwd, workspace)
                self.assertNotIn(prompt, args)
                self.assertNotIn("--dangerously-skip-permissions", args)
                if name == "agy":
                    self.assertFalse(json.loads(args[args.index("--settings") + 1])["useG1Credits"])
                else:
                    self.assertNotIn("--json-schema", args)
                    self.assertNotIn("--tools", args)
                    self.assertFalse((workspace / "brief.txt").exists())

    def test_uncertain_workspace_write(self):
        with patch.object(d, "quota", return_value={"weekly": 90}), patch.object(
            d, "request", side_effect=d.Rejected("timeout")
        ):
            report = d.dispatch(("agy", "test"), 1, self.home / ".codex")
            self.assertTrue(report["verify_before_retry"])
            self.assertEqual(report["status"], "takeover")

    def test_grok_schema_output(self):
        result = {"summary": "ok", "evidence": [], "unknowns": []}
        self.assertEqual(d.answer("grok", {"is_error": False, "structured_output": result}), result)
        self.assertEqual(d.answer("grok", {"is_error": False, "result": "```json\n" + json.dumps(result) + "\n```"}), result)

    def test_grok_plain_workspace_response_needs_verification(self):
        raw = {"is_error": False, "result": "文件已写入"}
        with self.assertRaises(ValueError):
            d.answer("grok", raw)
        with patch.object(d, "quota", return_value={"weekly": 90}), patch.object(
            d, "request", return_value=raw
        ):
            report = d.dispatch(("grok", "task"), 2, self.home / ".codex")
            self.assertTrue(report["verify_before_retry"])
            self.assertEqual(report["result"]["summary"], raw["result"])
            self.assertTrue(report["result"]["unknowns"])


if __name__ == "__main__":
    unittest.main()
