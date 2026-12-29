# pRSI

pRSI works through the tickets of an epic with coding agents. It plans, implements, tests and reviews each ticket over several rounds, merges the finished ones into one epic branch, and opens **one pull request for a human to review**.

> **Status: early development.** The design, the configuration and the agent adapters are done. The pipeline itself is not implemented yet, so there is no `prsi run`.

## How it works

1. **Startup:** sort the tickets by priority, and stop if any of them depend on each other.
2. **Round 1:** plan each ticket in parts. Implement, test and commit every part on the ticket's own branch.
3. **Later rounds:** improve each finished ticket. Every round ends with reviews in new sessions.
4. **Final step:** merge the finished tickets one by one into the epic branch, and test each on a local stack.
5. **Finish:** run the full integration tests and open one pull request.

Agents write the code, but never decide whether it is good enough. Tests, coverage and a secret scan do, and a human merges.

It is built for hybrid use: a local model does the bulk of the coding through [Pi](https://github.com/earendil-works/pi), and Claude plans and reviews. You choose the agent for each step in [`prompts.json`](src/prsi/resources/prompts.json).

## The whole flow

<p align="center">
  <img src="docs/pRSI_graph.svg" alt="pRSI flow diagram" width="100%">
</p>

Every box is described in [docs/spec.md](docs/spec.md).

## Setup

You need Linux or macOS, [uv](https://docs.astral.sh/uv/), git, and Pi for the local steps.

```bash
git clone https://github.com/tim4it/prsi.git
cd prsi
uv sync
uv run pytest
cp prsi.example.toml prsi.toml      # then set your repository and commands
uv run prsi check prsi.toml
```

Claude steps use your own Anthropic API key from `ANTHROPIC_API_KEY`. Local steps use a model from `~/.pi/agent/models.json`.

**Run pRSI in a container.** The agents run shell commands without asking, and Pi has no permission checks.

## Repository

| Path | Content |
|---|---|
| `docs/` | Specification and diagram |
| `src/prsi/` | pRSI |
| `src/prsi/resources/` | Prompts and the agent for each step |
| `packages/run-pi/` | Library that runs Pi from Python |
