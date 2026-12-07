# HollowForge agent workflow

## Work from an issue

Every repository change, investigation, documentation update, or maintenance task must have a HollowForge [GitHub issue](https://github.com/NoobletsGaming/hollow-forge/issues). Read the issue, its prerequisites, its acceptance checks, and its latest comments before starting. If there is no issue for the requested scope, get one filed through [New issue](https://github.com/NoobletsGaming/hollow-forge/issues/new) first. Record any newly discovered work on a linked issue. Keep changes within the claimed scope.

Verify that prerequisites are satisfied and the issue is available before claiming it. Replace its existing `status: …` label with `status: in-progress` and post a start comment with the intended deliverable, approach, and verification. Coordinate in the issue if another contributor is already working on it. Use the issue number in the branch or commit message and link the issue in any pull request.

## Keep the issue current

Use one workflow status. Preserve area, type, priority and review labels when changing status.

| Label | When to use it |
| --- | --- |
| `status: backlog` | Work is queued or depends on unfinished work. |
| `status: ready` | The issue is actionable and prerequisites are satisfied. |
| `status: in-progress` | A contributor has claimed the issue and started work. |
| `status: blocked` | Work cannot proceed. Comment with the cause, evidence, and what will unblock it. |
| `status: review` | Deliverables and verification evidence are posted for review. |
| `status: verified` | Acceptance checks and required human review are complete. |

Post a comment at meaningful implementation checkpoints, on material decisions or changes in scope, when blocked or unblocked, and when submitting work for review. Include what changed, relevant decisions, evidence links or paths, and the next action. Keep secrets, local personal paths, proprietary inputs, and artifacts without verified sharing rights out of the public issue.

Before moving an issue to `status: review`, check its implementation and verification lists, link the pull request or commit and shareable artifacts, record commands and outcomes, and call out skipped, failing, or unverified checks with reasons. Record versions, seeds, and workload measurements when they affect reproducibility. Use `status: verified` only after verification and any required reviewer approval are recorded. A `human-review-required` issue needs a human decision on the issue before verification or closure. When the issue is complete, post the outcome and link its next issue or follow-up. For milestone checkpoints, record the demo, maintainer feedback, and linked follow-ups.

## When GitHub is unavailable

Try the GitHub connection and an authorized authenticated fallback when available. If you still cannot read or update the issue, tell the user which operation failed and which changes are pending. Use the exact existing issue URL, in the form `https://github.com/NoobletsGaming/hollow-forge/issues/<number>`, with the actual number substituted. If a new issue is needed, link [New issue](https://github.com/NoobletsGaming/hollow-forge/issues/new) and provide a copy-ready issue title and Markdown description.

Ask the user to open the exact issue link, paste and submit a completed Markdown comment, and use **Labels** in the issue sidebar to remove the exact old status label and add the exact new one. Spell out both label names. Keep the other labels selected. Ask them to confirm the update or share the posted comment link. If the previous status is unknown, ask them to remove any other `status: …` label and add the requested status. If they cannot edit labels, ask them to confirm who can apply the change.

Provide a ready-to-paste Markdown block, replacing all placeholders with the actual update.

```markdown
### HollowForge work update

- Issue: #<number>
- Status: `status: <new-status>`
- Work completed: <specific changes or “Start of work”>
- Verification: <commands, results, and any pending checks>
- Evidence: <commit, pull request, logs, or approved artifact links>
- Blocker or decision: <specific details, or “None”>
- Next action: <next step and issue link if relevant>
```

If the issue or its scope cannot be verified, get the user to provide it before starting. If a claim could not be recorded, wait for the user's confirmation that the claim is visible on GitHub. For already-claimed work, continue only within the last verified scope while you collect evidence. Reconcile pending updates when GitHub access returns and check for the user's comment before posting a duplicate. Verify issue state and labels before reporting that GitHub was updated.
