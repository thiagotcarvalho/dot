---
type: rule
tags: [git, workflow]
repo: none
created: 2026-07-23
---
# Git Conventions

Standing rules for how agents interact with git in the user's repos. These override any harness default (including the background-job "shipping is part of the task" behavior). User instructions win.

## The Rules

1. **Never `git add`, `git commit`, or `git push`.** The user stages, commits, and pushes everything themselves. Leave completed work uncommitted in the working tree (or worktree) for review. This is one case of [explicit-go-for-outward-actions](explicit-go-for-outward-actions.md).
2. **No AI attribution in git artifacts.** No `Co-Authored-By: Claude ...` trailer on commits; no "🤖 Generated with [Claude Code]..." tail on PR bodies or descriptions.
3. **Short, single-subject lines.** Commit and PR subjects aim for ≤50 chars, hard ceiling ~72 (GitHub's visible limit). If the commit message requires a `+` or `&`, the commit holds too much context. Split the commit into smaller pieces.
4. **No commit body.** Commits should not have a body, just a subject line. Put the detail in the PR description, so that the commit history stays easy to scan.
5. **Generate commit messages for the user.** After work is completed, generate a [Conventional-Commit](https://www.conventionalcommits.org/en/v1.0.0/)-style commit message for the user.
6. **Bundle work into logical commits.** Split a change into the smallest self-contained units that each do one thing and leave the tree working. Sequence and present the work so each bundle maps to one commit with its own message, rather than one large commit at the end. This keeps history auditable (a reader follows the flow of work) and forces more intentional design, since you decide the units up front. See [state-the-problem](state-the-problem.md).
7. **Don't narrate a PR in its comments.** One PR body describing the change is enough. Do not post a new comment after every commit; a reviewer reads the diff and the body, not a running commentary. If a later commit changes what the PR body claims, edit the body instead of appending. A comment is for something a reviewer genuinely cannot get from the diff — a decision taken mid-review, or an answer to a question they asked.
8. **Name each new worktree `<repo>-wt-<topic>`.** The directory name holds the repo name, then `-wt-`, then a short topic, for example `<repo>-wt-some-new-feature` (user, 2026-10-27). This applies to each worktree that an agent creates, also through a harness tool or a skill. An existing worktree keeps its name.
9. **Fix each review comment in its own commit.** The commits tell the story of how the PR was built, including its review. A reviewer's comment on committed code gets one new commit for its fix. This applies to a PR on GitHub and to a review of a local branch. Do not amend, squash, or fix up the fix into an earlier commit. Two comments that ask for the same change are one request, so one commit fixes both.
   - In a stack, the commit goes in the PR that holds the code.
   - A finding on uncommitted work, as in [review-before-commit](review-before-commit.md), is fixed before the first commit.
10. **Let CI test the end state.** The end state is the last commit of a pull request. Make the changes first. Do not wait for a CI run to finish before the next commit or the next push. Before you report the work as done, read the CI result of the last commit. When CI fails, find the cause. Then fix the cause. Do not weaken or skip the check.
    - This rule covers only the wait for CI. The local checks and the review of [review-before-commit](review-before-commit.md) still come before each commit.
    - Each commit and each push still need their own go, per [explicit-go-for-outward-actions](explicit-go-for-outward-actions.md).

## How to Apply

- Do the work: edit, test, verify. Then stop at the working tree. Report what changed and where, and hand off for the commit.
- Make a commit or a PR only when the user explicitly asks for it in the moment. Then give the commit a subject-only message. Put the detail in the PR description. Attribute nothing to AI.
- Creating an isolated worktree for editing is fine, with the name that rule 8 gives. Committing into it is not.

## Why

The user wanted this rule because an agent committed finished work without a request on 2026-07-14. The user wanted rule 9 because the commits must tell the story of the PR's implementation, on 2026-12-02. The user wanted rule 10 because a CI run for each commit makes progress slow, on 2026-12-03.

## Related

[state-the-problem](state-the-problem.md) · [explicit-go-for-outward-actions](explicit-go-for-outward-actions.md) · [review-before-commit](review-before-commit.md) · [prove-it-where-it-runs](prove-it-where-it-runs.md) · [work-tracking](work-tracking.md)
