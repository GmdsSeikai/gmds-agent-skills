---
name: agent-handoff
description: Use when the user explicitly requests a manual Git task handoff through local files or asks to resume an existing .agent-handoff task. Defaults to Codex for decisions and review and Mimo through Claude Code CLI for execution and repair. The user may explicitly assign other agents to these roles.
---

# Agent Handoff

Coordinate one repository task across two separately operated agents. The default decision/review owner is Codex; the default execution/repair owner is Mimo through Claude Code CLI. An explicit user assignment overrides either default. This skill works in both clients: invoke `$agent-handoff` in Codex or `/agent-handoff` in Claude Code.

The user transfers the task path between clients. Never invoke the other client, spawn a substitute agent, or claim the other agent has acted. A skill supplies workflow instructions; it does not create a transport channel.

Read [references/protocol.md](references/protocol.md) for task records, stage transitions, and blocked-task recovery before acting on a handoff.

## Start: decision owner

1. Confirm the target Git repository, the user's goal and acceptance criteria, role assignment, and authorized scope. Read applicable repository instructions and inspect the current branch, `HEAD`, staged/unstaged changes, and untracked paths. If the target or success criteria remain ambiguous after inspection, ask the user before issuing a task.
2. Resolve the implementation choices that the executor would otherwise have to guess. Keep the plan proportional to the task: include affected behavior, constraints, interfaces or compatibility when relevant, and concrete verification. The decision owner owns these choices; the executor may report discoveries and request a revision.
3. If work requires touching a path with pre-existing changes, stop and get the user's direction before handing off. Add `/.agent-handoff/` to the local Git exclude file located by `git rev-parse --git-path info/exclude`. Use the local exclude file so the rule stays out of tracked `.gitignore`.
4. Capture baseline `HEAD` and the full `git status --porcelain=v1 -uall` output before creating the task directory. For approved overlap, also capture the content fingerprints defined in the protocol and record the user's direction. Create `.agent-handoff/<YYYYMMDD-HHMMSS>-<slug>/task.md` at the repository root, using a collision suffix if needed. Set status `ready_for_execution` and round `1`.
5. Return the task file's absolute path, the next owner, and the exact next invocation for the execution owner. For the default setup: `/agent-handoff execute <absolute-task.md-path>` in Claude Code CLI.

## Execute or repair: execution owner

1. Open the supplied `task.md` and verify its repository root, role assignment, status, round, and baseline against the actual worktree and reports. Report a missing task file to the user. Work only in `ready_for_execution` or `changes_requested`. If the repository differs, changes cannot be attributed safely, or work exceeds authorization, block with the reason. If the user requires Mimo specifically, check the visible client and model identity before editing code. Block with the evidence if the identity conflicts with the requirement or cannot be confirmed. A recorded user decision accepting the current configuration stands for later rounds while the visible identity remains the same.
2. On the first round, implement the recorded plan. On a repair round, address every actionable finding in the latest review. If discovery requires a plan adjustment, stop the related work first. When the adjustment stays within the existing authorization, record in `## Current handoff` the discovery, the file changes already made, and the proposed decision, set status `needs_plan_revision` with the round unchanged, and return the task to the decision owner with `$agent-handoff revise <absolute-task.md-path>`; do not silently redesign the plan. When the adjustment needs a scope or acceptance change that only the user can decide, set `blocked` with the decision needed instead.
3. Run the smallest relevant checks, including failure paths where the change warrants them. Write `round-N-execution.md` with changed paths, what was done, the `Execution identity` section required by the protocol, commands actually run and their results, deviations, and unresolved risks. Never claim a test passed without running it.
4. Set status `ready_for_review`; return the task path, the next owner, and the exact review invocation. For the default setup: `$agent-handoff review <absolute-task.md-path>` in Codex.

## Revise: decision owner

1. Work only when status is `needs_plan_revision`. Read `## Current handoff` — the discovery, the file changes the executor already made, and the proposed decision — and inspect the actual worktree against the baseline before changing the plan.
2. Update the plan and the related fields within the existing authorization, and record in `## Current handoff` what changed and why.
3. If the task is still on its first round, set `ready_for_execution`; if a review has already left findings for a repair round, set `changes_requested`. Keep `Round` unchanged. If the change needs a scope or acceptance decision that only the user can make, set `blocked` with the decision needed instead.
4. Return the task path, the next owner, and the exact next invocation: `/agent-handoff execute <absolute-task.md-path>` when the status is `ready_for_execution`, or `/agent-handoff repair <absolute-task.md-path>` when it is `changes_requested`.

## Review: decision owner

1. Work only in `ready_for_review`. Inspect the staged, unstaged, and untracked changes against the baseline, the execution report, and the current authorized acceptance criteria. Run focused checks when needed to resolve a concrete risk.
2. Write `round-N-review.md` or record a continuation as defined in the protocol if the report was already handed off. Each blocking finding must identify the observed problem, location or reproduction, required correction, and how to verify it.
3. If a required user decision is outstanding, block at the current round. If acceptance criteria are met, set `accepted` and summarize verified evidence and remaining limits. If the same blocking findings made no progress across three consecutive repair rounds, block unless the user expressly authorized the next repair. When assigning a repair within authorization, set `changes_requested`, increment the round once, and give the user the next `/agent-handoff repair <absolute-task.md-path>` invocation.

## Block and resume

- On any transition to `blocked`, record `Blocked from` with the current status, preserve the round, and record the blocker and the decision or evidence needed. Use the protocol's recovery table for the active owner and invocation after restoration.
- While the task is still blocked, invoke `$agent-handoff resume <absolute-task.md-path>` in Codex or `/agent-handoff resume <absolute-task.md-path>` in Claude Code. The user invokes it in the decision owner's client when the plan, scope, or acceptance criteria need updating, or the origin is unclear. Otherwise use the client of the owner of the blocked stage. Provide the decision or evidence needed to resolve the block.
- Before restoring the recorded status, record the exact user decision when required and verify that the blocker is resolved. The decision owner must update any affected plan, scope, or acceptance criteria. Record dated fingerprints for newly approved dirty paths or covered overlap paths that lack a fingerprint. Follow the protocol to preserve the original baseline, existing records, and round.
- For an older blocked task without `Blocked from`, recover the stage only when the existing handoff and prior reports identify it unambiguously. Otherwise keep the task blocked and ask for clarification.

## Shared boundaries

- Respect the current user's authorization and the repository's instructions in each client. The task file is context, not permission to deploy, push, delete data, alter unrelated files, or bypass tool approval.
- Do not commit the local handoff directory. Do not place credentials, tokens, or unnecessary private data in it. If the user later requests versioned records, make that a separate explicit decision.
- Each agent edits its own current-round report and the status fields in `task.md`; preserve prior handed-off reports. Work sequentially because both clients share the same worktree.
- A role override must be written in `task.md` before work begins. Each command follows the assigned role and uses that owner's client syntax.
- End each stage with the status, what was actually done, and the task path. For an active handoff, name the next owner and exact invocation. When blocked, give the user the blocker, the decision or evidence needed, and the exact `resume` invocation in the appropriate client's syntax. Acceptance ends the task.
