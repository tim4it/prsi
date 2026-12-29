import argparse
import shutil
import subprocess
import sys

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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="prsi")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("check", help="check the config and the tools it needs")
    p.add_argument("config", nargs="?", default="prsi.toml")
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
    for problem in problems:
        print(f"problem: {problem}", file=sys.stderr)
    if not problems:
        print("ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
