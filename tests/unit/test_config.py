from pathlib import Path

import pytest

from prsi.config import ConfigError, load_config

EXAMPLE = Path(__file__).parents[2] / "prsi.example.toml"


def load(tmp_path, old="", new=""):
    text = EXAMPLE.read_text("utf-8")
    assert old in text
    path = tmp_path / "prsi.toml"
    path.write_text(text.replace(old, new, 1), "utf-8")
    return load_config(path)


def test_example_is_valid(tmp_path):
    cfg = load(tmp_path)
    assert (cfg.loop.rounds, cfg.loop.checks_after_build, cfg.loop.max_attempts) == (6, 2, 3)
    assert cfg.models.local.model == "vllm/muse"


def test_whole_number_is_fine_for_money(tmp_path):
    assert load(tmp_path, "call_usd = 5.0", "call_usd = 5").budget.call_usd == 5.0


@pytest.mark.parametrize("old, new, message", [
    ("rounds = 6", "rounds = 0", "loop.rounds must be at least 1"),
    ("rounds = 6", "rounds = true", "loop.rounds must be int"),
    ("rounds = 6", "round = 6", r"\[loop\] unknown: round"),
    ("max_attempts = 3", "", r"\[loop\] missing: max_attempts"),
    ("gate = 95", "gate = 101", "coverage.gate"),
    ("final_reserve = 0.25", "final_reserve = 1.0", "final_reserve"),
    ('test = "pytest -q"', 'test = ""', "commands.test must not be empty"),
    ("[loop]", "[loop", "prsi.toml"),
])
def test_mistakes_are_reported(tmp_path, old, new, message):
    with pytest.raises(ConfigError, match=message):
        load(tmp_path, old, new)


def test_missing_file(tmp_path):
    with pytest.raises(ConfigError):
        load_config(tmp_path / "none.toml")
