"""Runs one agent step. Every call is a new session."""
from dataclasses import replace
from pathlib import Path

from prsi.agents.result import AgentResult
from prsi.config import Config
from prsi.prompts import Step, load_steps

__all__ = ["AgentResult", "ping", "run_step"]


async def run_step(name: str, repo: str | Path, cfg: Config, **values: str) -> AgentResult:
    step = load_steps()[name]
    return await _run(step, step.prompt(**values), repo, cfg)


async def ping(agent: str, repo: str | Path, cfg: Config) -> AgentResult:
    """One short read-only call, to see that the agent answers."""
    cfg = replace(cfg, budget=replace(cfg.budget, call_timeout_s=min(180, cfg.budget.call_timeout_s)))
    step = Step("ping", agent, file="", read_only=agent == "opus")
    result = await _run(step, "Reply with the word ok. Do not use any tools.", repo, cfg)
    if result.ok and not result.text.strip():
        return replace(result, ok=False, reason="empty answer")
    return result


async def _run(step: Step, prompt: str, repo: str | Path, cfg: Config) -> AgentResult:
    if step.agent == "opus":
        from prsi.agents.opus import run_opus

        return await run_opus(step, prompt, repo, cfg)
    from prsi.agents.local import run_local

    return await run_local(prompt, repo, cfg)
