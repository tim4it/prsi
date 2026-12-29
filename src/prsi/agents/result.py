from dataclasses import dataclass
from typing import Any

# Only the orchestrator talks to the issue tracker and the Git host, so agents get these empty.
HIDDEN_ENV = {"PRSI_TRACKER_TOKEN": "", "PRSI_HOST_TOKEN": ""}


@dataclass(frozen=True)
class AgentResult:
    ok: bool                # the agent finished normally; says nothing about the code
    reason: str
    text: str = ""
    data: Any = None        # answer of a step with a schema
    cost_usd: float = 0.0
