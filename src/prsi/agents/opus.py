"""Claude through the Claude Agent SDK."""
import asyncio
from pathlib import Path

from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKError, ResultMessage, query

from prsi.agents.result import HIDDEN_ENV, AgentResult
from prsi.config import Config
from prsi.prompts import Step

READ = ["Read", "Glob", "Grep"]
READ_GIT = ["Bash(git diff:*)", "Bash(git log:*)", "Bash(git show:*)"]
# The orchestrator owns branches and pushes. This is a guard rail, not a sandbox.
GIT_DENY = [f"Bash(git {c}:*)" for c in
            ("push", "commit", "checkout", "switch", "branch", "reset", "rebase", "merge", "stash")]


def build_options(step: Step, repo: str | Path, cfg: Config) -> ClaudeAgentOptions:
    schema = step.json_schema()
    return ClaudeAgentOptions(
        cwd=repo,
        model=cfg.models.opus.model,
        effort=cfg.models.opus.effort,
        system_prompt={"type": "preset", "preset": "claude_code"},
        setting_sources=["project"],        # the repo's CLAUDE.md, not personal settings
        strict_mcp_config=True,             # no MCP servers
        tools=[*READ, "Bash"] if step.read_only else [*READ, "Edit", "Write", "Bash"],
        allowed_tools=[*READ, *READ_GIT] if step.read_only else [*READ, "Edit", "Write", "Bash"],
        disallowed_tools=GIT_DENY,
        permission_mode="dontAsk",          # anything not allowed above is refused
        max_budget_usd=cfg.budget.call_usd,
        output_format={"type": "json_schema", "schema": schema} if schema else None,
        env=HIDDEN_ENV,
    )


async def run_opus(step: Step, prompt: str, repo: str | Path, cfg: Config) -> AgentResult:
    if step.goal:
        prompt = f"/goal {prompt}"
    final: ResultMessage | None = None
    error = ""
    try:
        async with asyncio.timeout(cfg.budget.call_timeout_s):
            async for message in query(prompt=prompt, options=build_options(step, repo, cfg)):
                if isinstance(message, ResultMessage):
                    final = message
    except TimeoutError:
        error = "timeout"
    except ClaudeSDKError as e:
        error = str(e)
    if final is None:
        return AgentResult(False, error or "no response")
    cost = final.total_cost_usd or 0.0
    # A failed run can still have subtype "success", so is_error decides.
    if error or final.is_error:
        return AgentResult(False, error or final.subtype, final.result or "", cost_usd=cost)
    if step.schema and final.structured_output is None:
        return AgentResult(False, "no structured answer", final.result or "", cost_usd=cost)
    return AgentResult(True, "done", final.result or "", final.structured_output, cost)
