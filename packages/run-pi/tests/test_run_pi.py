"""Uses a fake `pi`, so no model or Pi install is needed."""
import asyncio
import os
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

from run_pi import run_pi

FAKE_PI = """\
#!{python}
import json, os, sys, time
prompt = sys.stdin.read()
if prompt == "crash":
    sys.exit(1)
if prompt == "hang":
    open("pid", "w").write(str(os.getpid()))
    time.sleep(60)
reason = "length" if prompt == "long" else "stop"
text = os.environ.get("ANSWER") or " ".join(sys.argv[1:])
for event in (
    {{"type": "session"}},
    {{"type": "message_end", "message": {{"role": "assistant", "stopReason": reason,
      "content": [{{"type": "text", "text": text}}], "usage": {{"output": 5}}}}}},
    {{"type": "agent_settled", "aborted": False}},
):
    print(json.dumps(event))
"""


class RunPiTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.pi = self.repo / "pi"
        self.pi.write_text(textwrap.dedent(FAKE_PI).format(python=sys.executable))
        self.pi.chmod(0o755)

    def run_fake(self, prompt, **kw):
        return run_pi(prompt, self.repo, pi=str(self.pi), **kw)

    def assert_stopped(self):
        with self.assertRaises(ProcessLookupError):
            os.kill(int((self.repo / "pid").read_text()), 0)

    async def test_success(self):
        r = await self.run_fake("hi", env={"ANSWER": "Done."})
        self.assertEqual((r.ok, r.reason, r.text, r.output_tokens), (True, "stop", "Done.", 5))

    async def test_options_reach_pi(self):
        r = await self.run_fake("hi", model="vllm/other", extra_args=["--no-mcp"])
        self.assertIn("--model vllm/other", r.text)
        self.assertIn("--no-mcp", r.text)

    async def test_cut_off_output_is_not_ok(self):
        r = await self.run_fake("long")
        self.assertEqual((r.ok, r.reason), (False, "length"))

    async def test_crash(self):
        r = await self.run_fake("crash")
        self.assertEqual((r.ok, r.reason), (False, "no response"))

    async def test_timeout_stops_pi(self):
        r = await self.run_fake("hang", timeout=1)
        self.assertEqual((r.ok, r.reason), (False, "timeout"))
        self.assert_stopped()

    async def test_cancel_stops_pi(self):
        task = asyncio.create_task(self.run_fake("hang"))
        await asyncio.sleep(1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assert_stopped()


if __name__ == "__main__":
    unittest.main()
