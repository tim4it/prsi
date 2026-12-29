# Rules for working on pRSI

- `docs/spec.md` is the source of truth. Use its box IDs in code comments and commit messages. If code has to differ, change the spec and `docs/pRSI_graph.dot` in the same commit.
- Follow the build order at the end of the spec. Finish one step, with tests, before the next.
- Decisions belong in code, never in a prompt or an agent's answer.
- `run_pi` must never import from `prsi`.
- Resources that are needed at runtime go in `src/prsi/resources`. In prompts, `$name` is a placeholder and `$$` is a dollar sign.
- Tests never call a real model, tracker or Git host. Use a real git repository in a temporary folder and fake agents.
- No credentials, company names or real ticket keys in the repository. Examples use `PROJ-123`.
- Create files only when they are needed. No empty modules or placeholder functions.

## Layout

Put new code here. Create a file or folder when its build step needs it.

```
src/prsi/
  cli.py          the prsi command
  config.py       prsi.toml
  prompts.py      loads prompts.json and the prompts
  pipeline.py     order of rounds, tickets and boxes
  state.py        state store
  steps/          startup, build, improve, branch check, final step, finish
  agents/         opus.py, local.py
  services/       git, gates, local stack, issue tracker, Git host
  resources/      prompts.json, prompts/, schemas/
tests/
  unit/           fast, no network
  integration/    real git, fake agents
  resources/      sample tickets and a sample repository
packages/run-pi/  separate library with its own tests
```

## Commands

`uv sync`, `uv run pytest`, `uv run prsi check prsi.toml` (`--live` calls the real models and costs money)

After a change to the diagram: `dot -Tsvg docs/pRSI_graph.dot -o docs/pRSI_graph.svg`
