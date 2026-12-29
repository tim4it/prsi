import asyncio
from dataclasses import replace
from pathlib import Path

import pytest
from claude_agent_sdk import ClaudeSDKError, ResultMessage
from run_pi import PiResult

from prsi.agents import local, opus, ping, run_step
from prsi.config import load_config

CFG = load_config(Path(__file__).parents[2] / "prsi.example.toml")
REVIEW = {"ticket": "PROJ-1", "base_branch": "main"}
IMPROVE = {"ticket": "PROJ-1", "findings": "none", "test_command": "pytest", "target": "98"}
FIX = {"ticket": "PROJ-1", "problems": "one test fails"}


def message(**kw):
    values = dict(subtype="success", duration_ms=1, duration_api_ms=1, is_error=False,
                  num_turns=1, session_id="s", total_cost_usd=0.5, result="text")
    return ResultMessage(**{**values, **kw})


@pytest.fixture
def claude(monkeypatch):
    """Replaces the SDK's query(). Set .messages, .error or .delay; read .prompt and .options."""
    class Fake:
        messages, error, delay = [message()], None, 0

        async def query(self, prompt, options):
            self.prompt, self.options = prompt, options
            for m in self.messages:
                yield m
            await asyncio.sleep(self.delay)
            if self.error:
                raise self.error

    fake = Fake()
    monkeypatch.setattr(opus, "query", fake.query)
    return fake


def run(name, values, cfg=CFG):
    return asyncio.run(run_step(name, "/repo", cfg, **values))


def test_review_is_read_only_and_structured(claude):
    claude.messages = [message(structured_output={"findings": []})]
    r = run("review", REVIEW)
    assert (r.ok, r.data, r.cost_usd) == (True, {"findings": []}, 0.5)
    o = claude.options
    assert "Edit" not in o.tools and "Write" not in o.tools
    assert "Bash" not in o.allowed_tools
    assert o.permission_mode == "dontAsk"
    assert o.output_format["type"] == "json_schema"
    assert o.max_budget_usd == 5.0
    assert o.env == {"PRSI_TRACKER_TOKEN": "", "PRSI_HOST_TOKEN": ""}


def test_improve_uses_goal_and_cannot_push(claude):
    assert run("improve", IMPROVE).ok
    assert claude.prompt.startswith("/goal The ticket below")
    assert "Edit" in claude.options.allowed_tools
    assert "Bash(git push:*)" in claude.options.disallowed_tools


def test_missing_structured_answer_fails(claude):
    r = run("review", REVIEW)
    assert (r.ok, r.reason, r.cost_usd) == (False, "no structured answer", 0.5)


def test_error_with_subtype_success_fails(claude):
    claude.messages = [message(is_error=True)]
    assert not run("improve", IMPROVE).ok


def test_sdk_error_keeps_the_cost(claude):
    claude.error = ClaudeSDKError("budget reached")
    r = run("improve", IMPROVE)
    assert (r.ok, r.reason, r.cost_usd) == (False, "budget reached", 0.5)


def test_timeout(claude):
    claude.messages, claude.delay = [], 5
    cfg = replace(CFG, budget=replace(CFG.budget, call_timeout_s=0.05))
    r = run("improve", IMPROVE, cfg)
    assert (r.ok, r.reason) == (False, "timeout")


def test_local_step_runs_pi(monkeypatch):
    seen = {}

    async def fake(prompt, repo, **kw):
        seen.update(kw, prompt=prompt, repo=repo)
        return PiResult(False, "length", "cut off", 7)

    monkeypatch.setattr(local, "run_pi", fake)
    r = run("fix", FIX)
    assert (r.ok, r.reason, r.text) == (False, "length", "cut off")
    assert seen["model"] == "vllm/muse"
    assert seen["env"]["PRSI_HOST_TOKEN"] == ""
    assert "one test fails" in seen["prompt"]


def test_pi_not_installed(monkeypatch):
    async def fake(*a, **kw):
        raise FileNotFoundError("pi")

    monkeypatch.setattr(local, "run_pi", fake)
    assert run("fix", FIX).reason == "pi not found"


def test_ping_is_read_only_and_needs_an_answer(claude):
    assert asyncio.run(ping("opus", "/repo", CFG)).ok
    assert "Edit" not in claude.options.tools
    claude.messages = [message(result="")]
    assert asyncio.run(ping("opus", "/repo", CFG)).reason == "empty answer"
