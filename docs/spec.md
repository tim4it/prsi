# pRSI v1 specification

The flow is drawn in [pRSI_graph.dot](pRSI_graph.dot) ([picture](pRSI_graph.svg)). This file says what each box does. Box IDs are the same in both. If they disagree, fix both in the same commit.

## Rules for the whole flow

- **The orchestrator decides, agents only work.** Gates, commits, merges, pushes, tracker comments and the PR are plain code. An agent saying "done" never counts.
- **Every agent step is a new session.** Prompt and agent come from `src/prsi/resources/prompts.json`.
- **Gates** all have to pass:
  1. the test command exits 0
  2. diff coverage against the base branch is at least `coverage.gate`
  3. total coverage is not lower than on the base branch
  4. the secret scan is clean
- **Target and gate differ.** A target is written into the prompt. A gate is checked by code.
- **K** (`loop.max_attempts`) limits every gate and every agent step. An agent error, a timeout or a used-up call budget is a failed attempt.
- **Every push** runs the secret scan first, over all commits being pushed. A hit blocks the push.
- **After every agent step,** check that the branch and HEAD are unchanged. If the agent committed or switched branches, the attempt failed: restore the state from before.
- **Findings:** an open blocker or major finding means not READY. Minor findings only go into the review guide. A review that fails K times counts as an open blocker.
- **Hotspot:** code an agent changed after the last review. Listed first in the PR.
- **Credentials** come from `PRSI_TRACKER_TOKEN` and `PRSI_HOST_TOKEN`. Agents never get them.
- **One run per epic.** A lock file prevents a second one.

## State store

A JSON file outside the target repository, in `~/.local/state/prsi/<epic>/`, next to the logs and worktrees. Written after every step, to a temporary file that is then renamed.

- **Run:** ordered tickets, round, stage (rounds, final, finish), cost, base commit
- **Per ticket:** branch, status (`pending`, `ready`, `failed`, `merged`, `skipped`), plan parts and which are done, check number v, open findings, hotspots, reason, cost

After a crash, the same command continues from here. A half-finished step is thrown away and repeated.

## Startup

| Box | What it does | Next |
|---|---|---|
| `S0` | Load the open tickets of the epic: key, title, description, priority, rank, links | `VAL` |
| `VAL` | At least 1 ticket, valid config, tests pass on the base branch | yes `S1`, no `STOP0` |
| `STOP0` | Report the reason, exit | end |
| `S1` | Sort by priority, then tracker rank, then key | `IC` |
| `IC` | Is a ticket blocked by another ticket of the epic, or by an unfinished ticket outside it? | yes `STOP1`, no `AC` |
| `STOP1` | Report the linked tickets, exit | end |
| `AC` | Step `dependencies`: hidden dependencies in the descriptions. Failing K times stops the run | yes `STOP2`, no `S2` |
| `STOP2` | Report each pair with its quote, exit | end |
| `S2` | Save the ordered list. It stays fixed for the whole run | `RD` |
| `ST` | The state store, see above | |

## Rounds

| Box | What it does | Next |
|---|---|---|
| `RD` | Checked before every ticket: `r <= R`, and spent cost is below `run_usd * (1 - final_reserve)` | yes `TK`, no `CFT` |
| `TK` | Next ticket in this round | yes `W`, none left `RN` |
| `RN` | `r = r + 1` | `RD` |
| `W` | Are all plan parts of this ticket done? No plan yet means no | yes `LK`, no `B1` |

### Build

| Box | What it does | Next |
|---|---|---|
| `B1` | Create `feature/<KEY>-<short-name>` from the base branch, or reuse the stored branch | `PL` |
| `PL` | Step `plan`, skipped if a plan exists. The answer is a list of parts | `PC`, failed K times `WIP` |
| `PC` | Write the plan to `docs/plans/<KEY>.md`, commit, push | `PT` |
| `PT` | Step `implement` for the next open part | `PG1` |
| `PG1` | Gates | yes `CP`, no `PF1`, K reached `WIP` |
| `PF1` | Step `fix` with the gate output | `PG1` |
| `CP` | Commit and push this part, mark it done | `MP` |
| `MP` | More open parts? | yes `PT`, no `C` with v = 1 |
| `WIP` | Save the stopped part, commit and push as WIP. If the secret scan hits, discard the part instead | `LS` |

### Improve

| Box | What it does | Next |
|---|---|---|
| `LK` | Check out the stored branch, pull | `GL` |
| `GL` | Step `improve` with the open findings. See "Improve and /goal" | `TP` |
| `TP` | Gates. No changes at all is also fine | yes `C` with v = 1, no `DS` |
| `DS` | Discard the local changes, log | `LS` |

### Branch check

V is `checks_after_build` after a build and `checks_after_improve` after an improve.

| Box | What it does | Next |
|---|---|---|
| `C` | Step `review`. Save the findings | `FD` |
| `FD` | Any findings? | yes `F`, no `PG` |
| `F` | Step `fix` with the findings, commit locally | `VV` |
| `VV` | `v < V` | yes `C` with v + 1, no `PG` |
| `PG` | Gates | yes `PU`, no `PF`, K reached `DF` |
| `PF` | Step `fix` with the gate output | `PG` |
| `DF` | Drop the fix commits, push the last good state, keep the findings open | `LS` |
| `PU` | Commit, push, close the fixed findings | `LS` |

### Ticket status

| Box | What it does | Next |
|---|---|---|
| `LS` | On the pushed branch: all parts done, gates pass, no open blocker or major finding | yes `RY`, no `FL` |
| `RY` | Status `ready`. The latest round wins | `NX` |
| `FL` | Status `failed`, with the reason | `NX` |
| `NX` | Next ticket | `RD` |

## Final step

| Box | What it does | Next |
|---|---|---|
| `CFT` | Tracker comment on every ticket that is not READY: reason and log | `RDY` |
| `RDY` | Any READY ticket? | yes `EB`, no `NOPR` |
| `NOPR` | Report, exit | end |
| `EB` | Create `epic/<KEY>-<short-name>` from the latest base branch, or reuse it on resume | `UPS` |
| `UPS` | `stack.up`, once | `STK` |
| `STK` | Did it start? Up to K attempts | yes `UP`, no `STOPS` |
| `STOPS` | Remove the stack, keep the state for a resume, exit | end |
| `UP` | Next READY ticket in startup order. Merge the epic branch into its branch | `CF` |
| `CF` | Conflicts? | yes `RS`, no `TS` |
| `RS` | Step `resolve_conflicts`. The plans of merged tickets come from their ticket branches | `TS` |
| `TS` | No conflict markers, gates pass | yes `SQ`, no `FX`, K reached `SK` |
| `FX` | Step `fix`, hotspot | `TS` |
| `SK` | Status `skipped`, tracker comment | `MR` |
| `SQ` | Squash-merge into the epic branch, locally. Remove `docs/plans/<KEY>.md`. One commit: `<KEY>: <title>` | `RDP` |
| `RDP` | `stack.reset`, then `stack.deploy` | `SM` |
| `SM` | Gates, `stack.smoke`, and this ticket's integration tests | yes `PE`, no `SF`, K reached `RV` |
| `SF` | Step `fix`, amended into the ticket commit, hotspot | `RDP` |
| `RV` | Reset the epic branch to before this ticket, status `skipped`, tracker comment | `MR` |
| `PE` | Push the epic branch | `JN` |
| `JN` | Status `merged`, tracker comment | `MR` |
| `MR` | More READY tickets? | yes `UP`, no `MG` |

## Finish

| Box | What it does | Next |
|---|---|---|
| `MG` | At least one ticket merged? | yes `XT`, no `NOM` |
| `NOM` | Report, remove the stack, exit | end |
| `XT` | Step `cross_ticket_tests`, commit. If it fails K times, continue and say so in the PR | `RDE` |
| `RDE` | `stack.reset`, then `stack.deploy` | `IT` |
| `IT` | Gates and `stack.integration` | yes `PR`, no `IF`, K reached `PRD` |
| `IF` | Find the ticket with `git bisect`, then step `fix` in a separate commit, hotspot | `RDE` |
| `PR` | Push, open one PR from the epic branch to the base branch, with the review guide | `TD` |
| `PRD` | The same as a draft, failures first | `TD` |
| `TD` | `stack.down`. Runs always, also after an error | `HU` |
| `HU` | A human reviews and merges. pRSI has ended | end |

**Review guide**, the PR description: hotspots; files changed by several tickets; then per ticket a summary, code and test files counted separately, coverage, open minor findings, rounds and cost; last, tickets that are not included and why. Plans are read from the ticket branches, because they are not on the epic branch.

## Improve and /goal

`/goal` is a Claude Code command. Pi does not have it.

- **`improve` on `opus`** (default): the prompt is sent as `/goal ...`. It is one attempt with its own loop, limited by the call budget and the timeout.
- **`improve` on `local`**: the orchestrator is the loop. Run the step, check the gates, and pass the failures to `fix`, up to K times, before `DS`.

Whatever `/goal` reports, `TP` decides.

## Not in v1

- running tickets in parallel
- `prsi cleanup <EPIC>`: delete the branches of merged tickets once the PR is merged
- trackers other than Jira, Git hosts other than Bitbucket. Keep both behind a small interface

## Build order

Each step ends with something that runs, tested against a real git repository with fake agents.

1. **One part:** `PT`, `PG1`, `PF1`, `CP`, with the gates and one ticket from a file
2. **One ticket:** build, branch check and status, with the state store and resume
3. **All rounds:** startup, `RD`, `TK`, improve, budget. Try `/goal` through the SDK here first
4. **Final step and finish,** with the local stack
5. **Jira and Bitbucket**
