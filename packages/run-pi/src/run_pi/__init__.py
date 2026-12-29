"""Run one Pi coding agent session from Python."""
from __future__ import annotations

import asyncio
import json
import os
import signal
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

__all__ = ["PiResult", "run_pi"]


@dataclass(frozen=True)
class PiResult:
    ok: bool            # Pi finished normally; says nothing about the code
    reason: str         # "stop", "length", "error", "aborted", "timeout", "no response"
    text: str           # final answer
    output_tokens: int


async def run_pi(
    prompt: str,
    repo: str | os.PathLike[str],
    *,
    model: str = "vllm/muse",
    thinking: str = "high",
    timeout: float = 3600,
    env: Mapping[str, str] | None = None,
    extra_args: Sequence[str] = (),
    pi: str = "pi",
) -> PiResult:
    """Run Pi once in `repo` with a new session. `env` is added to the current environment."""
    proc = await asyncio.create_subprocess_exec(
        pi, "--mode", "json", "--no-session", "--no-approve",
        "--model", model, "--thinking", thinking, *extra_args,
        cwd=repo,
        env={**os.environ, **(env or {})},
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        limit=64 * 1024 * 1024,   # one JSON event can be large
        start_new_session=True,   # so stopping Pi also stops its builds and tests
    )
    last: dict | None = None
    tokens = 0
    settled = False

    async def read() -> None:
        nonlocal last, tokens, settled
        try:
            proc.stdin.write(prompt.encode())
            await proc.stdin.drain()
        except (BrokenPipeError, ConnectionResetError):
            pass                  # Pi exited early; reported below
        proc.stdin.close()
        async for line in proc.stdout:
            event = json.loads(line)
            if event["type"] == "message_end" and event["message"]["role"] == "assistant":
                last = event["message"]
                tokens += last["usage"]["output"]
            elif event["type"] == "agent_settled":
                settled = not event["aborted"]
        await proc.wait()

    try:
        await asyncio.wait_for(read(), timeout)
    except asyncio.TimeoutError:
        return PiResult(False, "timeout", "", tokens)
    finally:                      # also runs when the caller cancels us
        if proc.returncode is None:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            await proc.wait()

    if last is None:
        return PiResult(False, "no response", "", tokens)
    reason = last["stopReason"]
    text = "".join(c["text"] for c in last["content"] if c["type"] == "text")
    return PiResult(proc.returncode == 0 and settled and reason == "stop", reason, text, tokens)
