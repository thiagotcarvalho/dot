---
type: rule
tags: [workflow, git, testing]
repo: none
created: 2026-08-17
---
# Review Before Commit

Every change gets an adversarial code review before it is committed. The review is a gate, not a courtesy pass at the end.

## The Rules

0. **NEVER commit without explicit permission, reviewed or not.** A clean review is not permission. Passing tests are not permission. The only thing that authorises a commit is the user asking for one, in the moment, for this change. Review is a gate the work passes *before* it is offered for commit; it never becomes the reason to commit. Same for `git add`, `git push`, and any PR. See [explicit-go-for-outward-actions](explicit-go-for-outward-actions.md) and [git-conventions](git-conventions.md).
1. **Uncommitted work is reviewed work.** Before handing a change off for commit, run an adversarial review of the working-tree diff. Report the findings, what was fixed, and what was rejected with the reason. A change outside a git repo gets the same review, for example an authored skill in `~/.agents/skills/` or a rule in the vault:
   - Before you edit, copy the files to `~/.cache/<task-id>/review-base/`.
   - Diff the changed files against that copy. A new file has no copy, so diff it as a new file.
   - Run the review before you report the change as done.
2. **The reviewer is not the author.** Use a separate agent, given the diff and the settled decisions it must not re-litigate. The default is a read-only omp reviewer that runs headless, started by the `adversarial-code-review` skill. omp selects its model. With `--watch`, the same reviewer runs in a `herdr` pane. A `reviewer` subagent also counts. An agent reviewing its own work grades its own homework.
3. **Verify every finding before acting on it.** Reproduce it. A finding that cannot be reproduced is reported as unverified, not fixed on faith. A finding that is wrong is rejected with evidence, not accepted to be agreeable. See the `receiving-code-review` skill.
4. **Fix what the review finds, then re-run the gate.** The repo's own checks (formatter, type checker, tests) pass after the fixes, not before them.
5. **Say what the review said.** The commit hand-off names the findings, their severity, and their disposition. "Reviewed, clean" is only acceptable when a reviewer actually ran and actually found nothing.
6. **Match the review to the change.** A changed line is an added or a deleted line of the diff.
   - Every commit gets a `review-names-and-comments` review. One review of the uncommitted diff covers every commit that you make from that diff. The fixes of its findings follow rule 7.
   - A later change gets its own names and comments review. An example is a fix for a review comment on committed code.
   - A change outside a git repo, as in rule 1, gets this review before you report the change as done.
   - Run `complete-code-review` one time, when a change of more than 100 changed lines is ready to commit. It includes the names and comments review.
   - When a change of 100 changed lines or fewer is ready to commit, run `adversarial-code-review` and `review-names-and-comments`. Start them together. Each one captures the same uncommitted diff.
   - For a review before the change is ready, run only `adversarial-code-review`.
   - For each review that is not a `complete-code-review`, this rule removes the `ponytail-review` pass of [ponytail-baseline](ponytail-baseline.md).
7. **Re-review one time, after all fixes.** Each extra re-review costs a full reviewer session.
   - Fix every finding of the review first. Then send all the fixes to the same reviewer in one combined re-review.
   - Do not start a re-review after each fix.
   - Do not split one diff by topic between two reviewers of the same kind. For example, do not use one reviewer for UI and one for data.
   - After the combined re-review, fix a low (P3) finding or a prose finding without a re-review. A prose finding is about a comment, a doc, or UI text.
   - Run one more re-review only when the reply holds a finding in code of medium severity (P2) or higher.
   - Medium or higher means critical, high, or medium. In `complete-code-review`, it means Critical or Important.
   - In `complete-code-review`, the first fix delta is the combined re-review. Send the second fix delta only for a finding in code of medium severity or higher.

## How to Apply

Do the steps in this sequence:

1. Finish the work.
2. Run the repo gate.
3. Dispatch the review.
4. Verify each finding. Fix it, or reject it with a reason.
5. Run the repo gate again.
6. Send one combined re-review.
7. Hand off for commit.

Batch the review with other waiting work rather than idling on it.

Scope it: give the reviewer the diff, the intent behind it, and the list of decisions already made, so the session is spent hunting defects instead of reopening settled questions.

## Why

The user wanted this rule because two review rounds each found a real defect that the author had missed on 2026-08-14. On 2026-11-18, the user extended it to changes outside a repo, after a separate review of the review-skill rework found a high defect in skill text. The user wanted rule 6 because reviews used about 40% of the Claude usage, on 2026-12-03. The user wanted rule 7 because one change took six re-review agents and most of a Codex 5-hour window, on 2026-12-16. On 2026-12-16, the user made the names and comments review mandatory for every commit.

## Related

[git-conventions](git-conventions.md) · [explicit-go-for-outward-actions](explicit-go-for-outward-actions.md) · [prove-it-where-it-runs](prove-it-where-it-runs.md) · [pr-reviews-to-terminal](pr-reviews-to-terminal.md)

Skills: `adversarial-code-review` (this rule's review), `complete-code-review` (the adversarial, Python, names-and-comments, ponytail, and security reviews together), `requesting-code-review`, `receiving-code-review`, and `verification-before-completion` (the superpowers plugin).
