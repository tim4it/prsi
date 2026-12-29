# Rules for working on pRSI

- `docs/spec.md` is the source of truth. Use its box IDs in code comments and commit messages. If code has to differ, change the spec and `docs/pRSI_graph.dot` in the same commit.
- Follow the build order at the end of the spec. Finish one step, with tests, before the next.
- Decisions belong in code, never in a prompt or an agent's answer.
- `run_pi` must never import from `prsi`.
- Resources that are needed at runtime go in `src/prsi/resources`. In prompts, `$name` is a placeholder and `$$` is a dollar sign.
- Tests never call a real model, tracker or Git host. Use a real git repository in a temporary folder and fake agents.
- No credentials, company names or real ticket keys in the repository. Examples use `PROJ-123`.
- Create files only when they are needed. No empty modules or placeholder functions.

Commands: `uv sync`, `uv run pytest`, `uv run prsi check prsi.toml`

After a change to the diagram: `dot -Tsvg docs/pRSI_graph.dot -o docs/pRSI_graph.svg`
