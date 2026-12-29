"""The agent steps: which agent runs a step, and with which prompt (resources/prompts.json)."""
import json
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from string import Template
from typing import Any

RESOURCES = files("prsi") / "resources"
AGENTS = ("opus", "local")


@dataclass(frozen=True)
class Step:
    name: str
    agent: str                      # "opus" or "local"
    file: str                       # prompt in resources/prompts
    read_only: bool = False         # may not change files (opus only)
    schema: str | None = None       # JSON answer, resources/schemas (opus only)
    goal: bool = False              # opus runs it with /goal

    def __post_init__(self) -> None:
        if self.agent not in AGENTS:
            raise ValueError(f"{self.name}: unknown agent {self.agent!r}")
        if self.agent == "local" and (self.read_only or self.schema):
            raise ValueError(f"{self.name}: read_only and schema need the opus agent")

    def prompt(self, **values: str) -> str:
        """Prompt text. A placeholder without a value raises KeyError."""
        text = (RESOURCES / "prompts" / self.file).read_text("utf-8")
        return Template(text).substitute(values)

    def json_schema(self) -> dict[str, Any] | None:
        if self.schema is None:
            return None
        return json.loads((RESOURCES / "schemas" / self.schema).read_text("utf-8"))


@cache
def load_steps() -> dict[str, Step]:
    data = json.loads((RESOURCES / "prompts.json").read_text("utf-8"))
    return {name: Step(name, **entry) for name, entry in data.items()}
