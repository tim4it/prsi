"""Settings from prsi.toml. Unknown or missing keys are errors, so typos don't go unnoticed."""
import tomllib
from dataclasses import dataclass, fields, is_dataclass
from pathlib import Path
from typing import Any, get_type_hints


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Project:
    repo: str
    base_branch: str


@dataclass(frozen=True)
class Loop:
    rounds: int
    checks_after_build: int
    checks_after_improve: int
    max_attempts: int


@dataclass(frozen=True)
class Coverage:
    target_build: int
    target_improve: int
    gate: int


@dataclass(frozen=True)
class Budget:
    run_usd: float
    call_usd: float
    final_reserve: float
    call_timeout_s: int


@dataclass(frozen=True)
class OpusModel:
    model: str
    effort: str


@dataclass(frozen=True)
class LocalModel:
    model: str
    thinking: str


@dataclass(frozen=True)
class Models:
    opus: OpusModel
    local: LocalModel


@dataclass(frozen=True)
class Commands:
    test: str
    diff_coverage: str
    total_coverage: str
    secret_scan: str


@dataclass(frozen=True)
class Stack:
    up: str
    reset: str
    deploy: str
    smoke: str
    integration: str
    down: str


@dataclass(frozen=True)
class Config:
    project: Project
    loop: Loop
    coverage: Coverage
    budget: Budget
    models: Models
    commands: Commands
    stack: Stack


def _build(cls: type, data: Any, path: str) -> Any:
    if not isinstance(data, dict):
        raise ConfigError(f"[{path}] must be a table")
    names = {f.name for f in fields(cls)}
    where = f"[{path}] " if path else ""
    if extra := sorted(data.keys() - names):
        raise ConfigError(f"{where}unknown: {', '.join(extra)}")
    if missing := sorted(names - data.keys()):
        raise ConfigError(f"{where}missing: {', '.join(missing)}")
    values = {}
    for name, kind in get_type_hints(cls).items():
        value, key = data[name], f"{path}.{name}" if path else name
        if is_dataclass(kind):
            values[name] = _build(kind, value, key)
            continue
        if kind is float and type(value) is int:
            value = float(value)
        if type(value) is not kind:
            raise ConfigError(f"{key} must be {kind.__name__}")
        if kind is str and not value.strip():
            raise ConfigError(f"{key} must not be empty")
        values[name] = value
    return cls(**values)


def load_config(path: str | Path) -> Config:
    try:
        data = tomllib.loads(Path(path).read_text("utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise ConfigError(f"{path}: {e}") from e
    cfg: Config = _build(Config, data, "")
    for f in fields(cfg.loop):
        if getattr(cfg.loop, f.name) < 1:
            raise ConfigError(f"loop.{f.name} must be at least 1")
    for f in fields(cfg.coverage):
        if not 0 <= getattr(cfg.coverage, f.name) <= 100:
            raise ConfigError(f"coverage.{f.name} must be between 0 and 100")
    if min(cfg.budget.run_usd, cfg.budget.call_usd, cfg.budget.call_timeout_s) <= 0:
        raise ConfigError("budget values must be greater than 0")
    if not 0 <= cfg.budget.final_reserve < 1:
        raise ConfigError("budget.final_reserve must be from 0 up to, but not including, 1")
    return cfg
