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

## Requirements

pRSI needs **both** agents installed and working, on Linux or macOS:

| Tool | Used for | Check |
|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/setup) | planning, reviews, improving, merge conflicts | `claude --version`, then run `claude` once and make sure it answers |
| [Pi](https://github.com/earendil-works/pi), with Node.js 22.19 or newer | implementing and fixing | `pi --version`, and `pi --list-models` shows your local model |
| [uv](https://docs.astral.sh/uv/) and git | running pRSI | `uv --version`, `git --version` |

**Claude Code** needs your own paid Claude account or an Anthropic API key. For pRSI, use an API key and set it as `ANTHROPIC_API_KEY`. Anthropic [asks for this](https://code.claude.com/docs/en/legal-and-compliance#authentication-and-credential-use) in projects built on the Agent SDK. pRSI starts the Claude Code version that comes with the SDK, so it can differ from your installed one.

**Pi** needs a running model, for example on [vLLM](https://docs.vllm.ai/), listed in `~/.pi/agent/models.json`:

```json
{
  "providers": {
    "vllm": {
      "baseUrl": "http://localhost:8000/v1",
      "api": "openai-completions",
      "apiKey": "none",
      "models": [{"id": "muse", "reasoning": true, "contextWindow": 131072, "maxTokens": 32768}]
    }
  }
}
```

Provider and id together are the model name in `prsi.toml`, here `vllm/muse`. Set `contextWindow` to what your server really offers, and leave out `reasoning` if the model has no thinking mode.

## Setup

```bash
git clone https://github.com/tim4it/prsi.git
cd prsi
uv sync
uv run pytest
cp prsi.example.toml prsi.toml      # then set your repository and commands
uv run prsi check prsi.toml         # config, repository and tools
uv run prsi check --live prsi.toml  # also one short test call to each model
```

**Run pRSI in a container.** The agents run shell commands without asking, and Pi has no permission checks.

## Repository

| Path | Content |
|---|---|
| `docs/` | Specification and diagram |
| `src/prsi/` | pRSI |
| `src/prsi/resources/` | Prompts and the agent for each step |
| `packages/run-pi/` | Library that runs Pi from Python |

## License

Copyright 2026 tim4it. Licensed under the [Apache License 2.0](LICENSE).
