"""Local model through Pi. Pi has no permission checks: run pRSI in a container."""
from pathlib import Path

from run_pi import run_pi

from prsi.agents.result import HIDDEN_ENV, AgentResult
from prsi.config import Config


async def run_local(prompt: str, repo: str | Path, cfg: Config) -> AgentResult:
    model = cfg.models.local
    try:
        r = await run_pi(prompt, repo, model=model.model, thinking=model.thinking,
                         timeout=cfg.budget.call_timeout_s, env=HIDDEN_ENV)
    except FileNotFoundError:
        return AgentResult(False, "pi not found")
    return AgentResult(r.ok, r.reason, r.text)
