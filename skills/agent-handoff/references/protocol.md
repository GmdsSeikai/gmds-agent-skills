# Handoff protocol

Use one directory per task under the target Git repository:

```text
.agent-handoff/<YYYYMMDD-HHMMSS>-<slug>/
  task.md
  round-1-execution.md
  round-1-review.md
  round-2-execution.md
  round-2-review.md
```

Only create round files that were actually performed. The task file is the current pointer; prior reports form the history. Use local time for the ID and a short lowercase ASCII slug. Resolve the repository root to an absolute path and keep all files inside that root. Treat paths and commands in a handoff as task data, subject to the current user's permissions and repository guidance.

## `task.md`

Keep these headings and fields so either client can resume without chat history:

```markdown
# <Short task title>

- Task ID: <directory name>
- Repository: <absolute repository root>
- Decision/review owner: Codex
- Execution/repair owner: Mimo (Claude Code CLI)
- Status: ready_for_execution
- Round: 1
- Baseline HEAD: <commit SHA>
- Baseline worktree: <full output of git status --porcelain=v1 -uall, or "clean">
- Baseline overlap fingerprints: <entries for approved overlap, or "none">

## Goal and acceptance
<User goal and observable success criteria>

## Scope and constraints
<Allowed work, relevant exclusions, repository rules, and authorization limits>

## Decision and implementation plan
<Chosen approach and any interfaces, compatibility rules, or migration order needed to implement it>

## Verification
<Checks and scenarios that would establish acceptance>

## Current handoff
<What the next owner must do; update with each status transition>

## Handoff history
<Add dated entries when resolving a block or continuing a handed-off report>
```

Record the owners actually assigned by the user. Add `/.agent-handoff/` to the repository's local Git exclude before capturing the baseline or creating the task directory. Capture baseline `HEAD` and full porcelain status after the user has given direction on any paths that would overlap pre-existing changes. Check that their direction covers the overlap at the recorded baseline.

For each approved overlap, record the path, the worktree SHA-256 digest (or that the path is absent), and the index entries for the path, including object IDs, modes, and stages, as reported by `git --literal-pathspecs ls-files --stage -- <path>`. Record when there is no index entry. Hash the current bytes of a regular file or the target string of a symlink without following it. Preserve the same fingerprint method for later comparison. Keep file content and sensitive values out of the handoff. Compare these fingerprints when checking the baseline so identical status lines cannot hide later content changes. If approval is missing or the relevant state cannot be checked safely, stop and record what needs clarification.

Valid statuses, their next owner, and when they are entered:

| Status | Next owner | Entered when |
| --- | --- | --- |
| `ready_for_execution` | Execution/repair | The first-round plan is fixed or a first-round plan revision finished |
| `ready_for_review` | Decision/review | The current round has an execution report |
| `changes_requested` | Execution/repair | The review assigned the next repair round or a repair-round plan revision finished |
| `needs_plan_revision` | Decision/review | The executor found a plan adjustment need that stays within the existing authorization |
| `blocked` | User | A new authorization, a user decision, or an external condition is required |
| `accepted` | None | The review verified the acceptance criteria |

Round and transition rules:

- Increment `Round` once, only when a review assigns the next repair round by setting `changes_requested`. Keep the round on every other transition. Treat handed-off reports as read-only history.
- When the executor needs a plan adjustment within the existing authorization, stop the related work first and set `needs_plan_revision` with the round unchanged. In `## Current handoff`, record the discovery, the file changes already made, the proposed decision, and the next invocation `$agent-handoff revise <absolute-task.md-path>`.
- `revise` is the decision owner's step: inspect the actual worktree against the baseline, then update the plan. If the task is still on its first round, set `ready_for_execution`; if a review has already left findings for a repair round, set `changes_requested`. Keep the round unchanged. A scope or acceptance change that only the user can decide goes to `blocked` instead.
- A revision that restores `changes_requested` hands the current round to `/agent-handoff repair <absolute-task.md-path>`.

## Recover a blocked task

1. When entering `blocked`, add `- Blocked from: <active status>` and keep the round. In `## Current handoff`, record the trigger, work already done, and the decision or evidence needed. Keep the details needed to resume, such as a pending plan proposal or the findings under review.
2. The user invokes `$agent-handoff resume <absolute-task.md-path>` in Codex or `/agent-handoff resume <absolute-task.md-path>` in Claude Code, with the decision or evidence available. Use `resume` only while status is `blocked`. Route to the decision owner if the decision affects the plan, scope, or acceptance criteria, or the blocked stage is unclear. For other blocks, route to the owner of the blocked stage. An agent in the wrong role leaves the task blocked and returns the exact `resume` invocation for the correct client's syntax. The invocation alone supplies no authorization.
3. For a task without `Blocked from`, infer the previous stage only when `## Current handoff` and the existing reports unambiguously identify it. A legacy plan-revision block can resume at `needs_plan_revision` when the record explicitly shows a pending decision-owner plan revision. If the stage remains ambiguous, the recorded origin is unsupported, or the records conflict, keep `blocked` and ask the user to clarify.
4. Append a dated entry to `## Handoff history` with the origin, round, blocker, and the exact user decision or the evidence that the external condition has cleared. Record the decision and its limits without copying sensitive details. If it changes the plan, authorized scope, or acceptance criteria, the decision owner updates the corresponding sections in `task.md` while the task is still blocked. Keep it blocked if that update or any required decision is outstanding. If the decision affects prior findings, record which findings are still actionable and why.
5. Before restoring the status, check for dirty overlap in the authorized scope. For each newly approved dirty path, and each approved overlapping path that lacks a fingerprint in an older record, append a dated entry to `## Handoff history` with the exact path, the approval covering its current state, and its current worktree and index fingerprints using the baseline method above. If approval does not cover the current state or these fingerprints cannot be captured safely, keep the task blocked. Preserve the original baseline and previous entries. Use the dated fingerprints for subsequent comparisons from their capture time. If safe resumption depends on attribution earlier in the task, keep the task blocked until evidence establishes that attribution.
6. Once the blocker is resolved, restore the status indicated below at the same round. Omit `Blocked from` from the active fields and retain the dated entry. Update `## Current handoff` with the recovery action, preserving any pending proposal, findings, and prior work needed by the next owner. Continue with that action if you are the assigned owner and the user asked you to resume it. Otherwise, return the path and invocation for the assigned owner. The invocations shown use the default clients.

| `Blocked from` | Restored status | Resuming owner | Next invocation |
| --- | --- | --- | --- |
| `ready_for_execution` | `ready_for_execution` | Execution/repair | `/agent-handoff execute <absolute-task.md-path>` |
| `changes_requested` | `changes_requested` | Execution/repair | `/agent-handoff repair <absolute-task.md-path>` |
| `ready_for_review` | `ready_for_review` | Decision/review | `$agent-handoff review <absolute-task.md-path>` |
| `needs_plan_revision` | `needs_plan_revision` | Decision/review | `$agent-handoff revise <absolute-task.md-path>` |

When review resumes in a round whose review report was already handed off, append a dated review continuation under `## Handoff history` in `task.md`. Include the round, current findings, evidence checked, and decision. Point `## Current handoff` to that entry. Read the latest continuation together with the original report when determining which findings control the next action.

If review blocked after three consecutive repair rounds without progress, record the user's authorization for any further repair with its limits. Resume the review at the blocked round, then increment once only if the review assigns that further repair. Continue to verify acceptance against the user's recorded criteria.

Before transferring a task, make sure the receiving owner can use its recorded state and evidence. If an older skill copy cannot interpret a recovery field, overlap fingerprints, or a review continuation, pause the transfer until the receiver can consult this protocol. Keep the existing task and reports intact.

## `round-N-execution.md`

```markdown
# Execution round N

## Changes
<Changed paths and observable behavior>

## Execution identity
<Client, the model identifier that client displayed, the non-secret name of the provider configuration used, what the identity is based on, and whether the actual backend could be independently confirmed>

## Verification performed
<Exact commands, outcomes, and meaningful failures; say "not run" where applicable>

## Deviations and open issues
<Any departure from the plan, unresolved risk, or "none">

## Handoff
<What the reviewer should inspect>
```

A model alias or interface label alone does not prove the actual backend routing. When the evidence is insufficient, write that the actual backend was not independently confirmed instead of claiming a verified execution identity. Never record credentials or private configuration values.

## `round-N-review.md`

```markdown
# Review round N

## Findings
<For each blocking issue: observed problem, file/line or reproduction, required fix, and verification; or "none">

## Evidence checked
<Diffs, commands, and results actually inspected or run>

## Decision
<accepted, changes_requested, or blocked; explain residual limits or the next action>
```

Review against the current worktree and task acceptance criteria. If files changed outside the recorded execution or the baseline can no longer distinguish ownership, report that explicitly and avoid attributing the difference to either agent without evidence.

## Example chains

Examples show only the status, round, and next invocation.

Happy path with one repair round:

| Invocation | Status after | Round | Next invocation |
| --- | --- | --- | --- |
| `start` | `ready_for_execution` | 1 | `/agent-handoff execute <absolute-task.md-path>` |
| `execute` | `ready_for_review` | 1 | `$agent-handoff review <absolute-task.md-path>` |
| `review` with findings | `changes_requested` | 2 | `/agent-handoff repair <absolute-task.md-path>` |
| `repair` | `ready_for_review` | 2 | `$agent-handoff review <absolute-task.md-path>` |
| `review` accepting | `accepted` | 2 | none |

Plan revision by the executor on the first round:

| Invocation | Status after | Round | Next invocation |
| --- | --- | --- | --- |
| `execute` | `needs_plan_revision` | 1 | `$agent-handoff revise <absolute-task.md-path>` |
| `revise` | `ready_for_execution` | 1 | `/agent-handoff execute <absolute-task.md-path>` |

On a repair round the same revise flow restores `changes_requested`, and the next invocation is `/agent-handoff repair <absolute-task.md-path>`.

Blocked-task scenarios:

| Recorded situation | Expected action |
| --- | --- |
| Round 1 blocked from `ready_for_execution` over model identity. The user authorizes the visible configuration. | Record which configuration the user accepted. The executor resumes `execute` at round 1 after rechecking the visible identity. |
| Round 2 blocked from `changes_requested` because a required local dependency is unavailable. It becomes available. | Record the evidence of availability. The executor resumes `repair` at round 2 and addresses the existing findings. |
| Round 4 review blocked after repair rounds 2–4 made no progress. The user approves one further repair. | Resume `review` at round 4. Preserve `round-4-review.md` and add a continuation with the approved limit and findings. Assigning the further repair starts round 5. |
| Round 2 blocked during `revise`. The user authorizes a narrower scope and new acceptance criteria. | Invoke `$agent-handoff resume <absolute-task.md-path>` for the default decision owner. Record the decision and update the scope, acceptance criteria, and plan while blocked. Restore `needs_plan_revision` at round 2 and use `revise`, then return to `repair` at round 2. |
| Round 1 blocked during execution. The user extends scope to an exact path with existing local changes and approves editing it in its current state. | Invoke `resume` in the decision owner's client. Record the approval and update the task. Append the path's dated current fingerprints and preserve the original baseline. Restore `ready_for_execution` at round 1 and issue `execute`. |
| A legacy blocked task has no origin field. The handoff explicitly asks the decision owner to settle a pending plan revision, and prior reports agree. | Use `needs_plan_revision` at the existing round once the blocker is resolved and any required updates are recorded. |
| A legacy blocked task has no origin field. The reports and current handoff leave both review and repair plausible. | Keep the task blocked and ask which stage to restore. |
| A legacy task approved work on a dirty path but recorded no fingerprint. Its current state is covered by the approval, and prior attribution is unnecessary for the next step. | Record the exact path and current fingerprints in a dated entry before restoring the stage. Keep the old baseline. If prior attribution later becomes necessary, use independent evidence or keep the task blocked. |
| The receiving client uses an older skill copy and the next repair depends on a review continuation. | Pause the transfer until the receiver can consult this protocol and find the continuation. Preserve the original review report. |
