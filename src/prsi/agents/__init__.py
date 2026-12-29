"""Runs one agent step. Every call is a new session."""
from pathlib import Path

from prsi.agents.result import AgentResult
from prsi.config import Config
from prsi.prompts import load_steps

__all__ = ["AgentResult", "run_step"]


async def run_step(name: str, repo: str | Path, cfg: Config, **values: str) -> AgentResult:
    step = load_steps()[name]
    prompt = step.prompt(**values)
    if step.agent == "opus":
        from prsi.agents.opus import run_opus

        return await run_opus(step, prompt, repo, cfg)
    from prsi.agents.local import run_local

    return await run_local(prompt, repo, cfg)
