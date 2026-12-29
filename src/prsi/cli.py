import argparse
import asyncio
import shutil
import subprocess
import sys

from prsi.agents import ping
from prsi.config import Config, ConfigError, load_config
from prsi.prompts import load_steps


def check(cfg: Config) -> list[str]:
    """Problems that would stop a run before it starts."""
    problems = []
    repo, base = cfg.project.repo, cfg.project.base_branch
    if shutil.which("git") is None:
        problems.append("git is not installed")
    else:
        git = subprocess.run(["git", "-C", repo, "rev-parse", "--verify", "--quiet",
                              f"refs/heads/{base}"], capture_output=True)
        if git.returncode != 0:
            problems.append(f"no git repository with branch {base!r} at {repo}")
    if any(s.agent == "local" for s in load_steps().values()) and shutil.which("pi") is None:
        problems.append("pi is not installed, but prompts.json uses the local agent")
    return problems


def check_live(cfg: Config) -> list[str]:
    """Calls every agent that prompts.json uses once."""
    problems = []
    for agent in sorted({s.agent for s in load_steps().values()}):
        r = asyncio.run(ping(agent, cfg.project.repo, cfg))
        if r.ok:
            print(f"{agent} answers" + (f" (${r.cost_usd:.2f})" if r.cost_usd else ""))
        else:
            hint = " (is the model server running?)" if agent == "local" else ""
            problems.append(f"{agent} does not answer: {r.text or r.reason}{hint}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="prsi")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("check", help="check the config and the tools it needs")
    p.add_argument("config", nargs="?", default="prsi.toml")
    p.add_argument("--live", action="store_true",
                   help="also make one short, paid test call to each agent")
    args = parser.parse_args(argv)

    try:
        cfg = load_config(args.config)
    except ConfigError as e:
        print(f"config error: {e}", file=sys.stderr)
        return 2
    for step in load_steps().values():
        model = cfg.models.opus.model if step.agent == "opus" else cfg.models.local.model
        print(f"{step.name:<20} {step.agent:<6} {model}")
    problems = check(cfg)
    if args.live and not problems:
        problems = check_live(cfg)
    for problem in problems:
        print(f"problem: {problem}", file=sys.stderr)
    if not problems:
        print("ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
