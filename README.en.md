# gmds-agent-skills

[简体中文](README.md) | **English**

Reusable agent skills. Each skill lives in `skills/<name>/` and has its own `SKILL.md`; supporting files stay beside it. More skills can be added as separate folders.

## Skills

| Skill | Purpose |
| --- | --- |
| [agent-handoff](skills/agent-handoff/SKILL.md) | Manually hand a Git repository task between a decision/review agent and an execution/repair agent. Defaults to Codex and Mimo through Claude Code CLI. |
| [chinese-expression](skills/chinese-expression/SKILL.md) | Coordinate Chinese conversation, writing, and slide text: remove empty hedging while preserving facts, conditions, author voice, and engineering checks. |
| [paper-reading-guide](skills/paper-reading-guide/README.en.md) | Understand a single computing paper through guided reading, retelling feedback, or full analysis, with examples and diagrams. Check claims against the source and export notes only when requested. |
| [paper-writing](skills/paper-writing/SKILL.md) | Verify LaTeX experiment results in read-only mode, or draft and revise results from supplied records and references and rebuild affected tables, figures, and the manuscript PDF. |

## Install

Copy the desired skill folder to each client that will use it:

- Codex loads user skills from `~/.agents/skills/` and project skills from `.agents/skills/` inside the project. See [Codex skill discovery](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills).
- Claude Code: `~/.claude/skills/`.

## Usage

For `chinese-expression`, use automatic discovery for Chinese conversation and writing, or invoke `$chinese-expression` in Codex or `/chinese-expression` in Claude Code. The skill is self-contained and loads guidance for conversation, prose, or slide content as needed. Existing authoring tools and engineering verification still own their workflows. See [source attribution](skills/chinese-expression/NOTICE.md).

For `agent-handoff`, invoke `$agent-handoff start <task description>` in Codex. A successful `start` delivers a local task file and the exact next invocation — the task itself is not sent anywhere. Unlike Orca, which delivers tasks to agents directly, the receiving client must be opened by the user with that path: `/agent-handoff execute <absolute-task.md-path>` in Claude Code. Transfer the path back to Codex for `$agent-handoff review <absolute-task.md-path>`, or `$agent-handoff revise <absolute-task.md-path>` when the executor returns a plan revision. The skill does not start the other client or include model credentials.

If the review requests changes, hand the same task file back to the executor and invoke `/agent-handoff repair <absolute-task.md-path>` in Claude Code.

For a `blocked` task, pass the decision or evidence to the owner named in the task record. Use `$agent-handoff resume <absolute-task.md-path>` in Codex or `/agent-handoff resume <absolute-task.md-path>` in Claude Code. See [blocked-task recovery](skills/agent-handoff/references/protocol.md#recover-a-blocked-task).

For `paper-reading-guide`, invoke `$paper-reading-guide` with a paper path or link. Choose guided reading, retelling, or full analysis, or ask a specific paper question directly. See its [README](skills/paper-reading-guide/README.en.md) for examples and optional PDF tool setup.

For `paper-writing`, invoke `$paper-writing` with the current LaTeX manuscript, experimental records, and references. See the [CVPR 2025 synthetic example](skills/paper-writing/examples/cvpr2025/HANDOFF.md) for build commands.
