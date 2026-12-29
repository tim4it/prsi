import subprocess
from pathlib import Path

import pytest

from prsi import cli
from prsi.agents import AgentResult

EXAMPLE = Path(__file__).parents[2] / "prsi.example.toml"


@pytest.fixture
def config(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-C", str(repo)]
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "init"], check=True)
    monkeypatch.setattr(cli.shutil, "which", lambda name: f"/bin/{name}")
    path = tmp_path / "prsi.toml"
    path.write_text(EXAMPLE.read_text("utf-8").replace("/path/to/your/repo", str(repo)), "utf-8")
    return path


def test_check_ok(config, capsys):
    assert cli.main(["check", str(config)]) == 0
    assert "implement            local  vllm/muse" in capsys.readouterr().out


def test_check_reports_missing_branch(config, capsys):
    config.write_text(config.read_text("utf-8").replace('"main"', '"master"'), "utf-8")
    assert cli.main(["check", str(config)]) == 1
    assert "'master'" in capsys.readouterr().err


def test_check_reports_missing_pi(config, monkeypatch, capsys):
    monkeypatch.setattr(cli.shutil, "which", lambda name: None if name == "pi" else name)
    assert cli.main(["check", str(config)]) == 1
    assert "pi is not installed" in capsys.readouterr().err


def test_check_bad_config(tmp_path):
    assert cli.main(["check", str(tmp_path / "none.toml")]) == 2


def test_live_calls_each_agent_once(config, monkeypatch, capsys):
    calls = []

    async def fake(agent, repo, cfg):
        calls.append(agent)
        if agent == "local":
            return AgentResult(False, "error")
        return AgentResult(True, "done", "ok", cost_usd=0.03)

    monkeypatch.setattr(cli, "ping", fake)
    assert cli.main(["check", "--live", str(config)]) == 1
    out = capsys.readouterr()
    assert calls == ["local", "opus"]
    assert "opus answers ($0.03)" in out.out
    assert "local does not answer: error (is the model server running?)" in out.err


def test_no_live_call_without_the_option(config, monkeypatch):
    monkeypatch.setattr(cli, "ping", None)
    assert cli.main(["check", str(config)]) == 0
