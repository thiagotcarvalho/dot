---
name: watchtower
description: >
  Use when the user asks to watch a pull request, the user's own or another
  person's, for example "watch PR 342" or "watch <PR URL> --watch". A poll waits
  with no model tokens. When another person posts feedback, the agent checks each
  request against the code and the goal of the pull request. It keeps each answer
  to the smallest change, with the ponytail skill. It drafts the reply, and the
  fix on the user's own pull request, and it waits for the user's go.
---

# Watchtower

This skill watches any pull request for feedback from other people. The user can be the author of the pull request, or another person can be the author. `scripts/pr_wait.py` polls GitHub about once a minute and uses no model. It exits when it finds a new review or comment by another person. It also exits when the pull request is merged or closed, or after 5 failed reads in sequence. The agent runs it as a background job, so the agent can end its turn while it waits.

Review requests often ask for more than their concern needs, and agents often accept them at full size. This skill uses the `ponytail` skill to keep each answer to the smallest change that serves the goal of the pull request.

The rules in `~/Developer/vault_name/brain/rules/` keep their authority over this skill. The rules that apply most are `explicit-go-for-outward-actions.md`, `review-before-commit.md`, `ponytail-baseline.md`, `git-conventions.md`, `write-on-the-users-behalf.md`, and `work-tracking.md`.

## Models

Each agent that this skill starts uses one of the standard models of `complete-code-review`. If the user names a model, use it.

- The watch agent of `--watch` uses GPT-6.1-Sol when the budget check in `~/.agents/skills/review-common/reviewers.md` gives `CODEX_ROOM=yes`. Otherwise, it uses Sonnet-5.5. Step 3 of [Start a Watch](#start-a-watch) sets the model.
- A reviewer follows the selection rules of the same file. The watch agent writes the fix, so a GPT-6.1-Sol watch agent gets a Sonnet-5.5 reviewer.
- Each other subagent uses the selection of the watch agent. Run the budget check, and set the model explicitly when you start the subagent.

## Examples

Watch in the current session:

```text
User: watch PR 7
Agent: I watch acme/widgets#7. I will tell you when another person posts feedback.
```

Watch in a new herdr pane:

```text
User: watch https://github.com/acme/widgets/pull/7 --watch
Agent: The watch runs in pane w5:p9, as agent watch-pr7.
```

This is one `feedback` output of `pr_wait.py wait`:

```json
{"event": "feedback",
 "items": [{"kind": "review_comments", "id": 9, "author": "reviewer", "time": "2026-11-25T16:00:00Z",
            "url": "https://github.com/acme/widgets/pull/7#discussion_r9", "path": "app.py", "line": 12,
            "in_reply_to_id": null, "state": null, "body": "Please rename this."}],
 "ack": "3f9c2a7b1d04"}
```

The other outputs are `{"event": "closed", "merged": true}` and `{"event": "error", "detail": "<gh error>"}`.

This is the table that the agent shows on a wake:

```markdown
| Item | Verdict | Draft reply |
| --- | --- | --- |
| [reviewer on app.py:12](https://github.com/acme/widgets/pull/7#discussion_r9) | Valid: `app.py:12` names a list `data`. | I renamed it to `claims` in [`abc1234`](https://github.com/acme/widgets/commit/<full sha>). |
| [reviewer on app.py:30](https://github.com/acme/widgets/pull/7#discussion_r11) | Valid, smaller fix: the reviewer asks for a retry class. One call needs retries, and `fetch()` at `app.py:30` takes a `retries` argument. | I passed `retries=3` to `fetch()` in [`def5678`](https://github.com/acme/widgets/commit/<full sha>), so I added no retry class. Do you need more than that? |
```

## Start a Watch

1. Get the pull request from the user's words. A number uses the repo of the current directory (`gh repo view --json nameWithOwner`). A URL gives the repo and the number.
2. Without `--watch`, go to step 4.
3. With `--watch`, do these steps, and then stop. The new agent continues from step 4.
   1. Check that the session runs inside herdr: `test "${HERDR_ENV:-}" = 1`. If it does not, tell the user, and stop.
   2. Read the layout with `herdr pane layout --pane "$HERDR_PANE_ID"`. Split to the right when the pane width is at least twice its height. Otherwise split down.
   3. Run `herdr pane split --current --direction <right|down> --cwd <repo checkout> --no-focus`. Read the new pane ID from `.result.pane.pane_id`.
   4. Run the budget check in `~/.agents/skills/review-common/reviewers.md`. When `CODEX_ROOM=yes`, set `MODEL=openai-codex/gpt-6.1-sol`. Otherwise, set `MODEL=anthropic/claude-sonnet-5-5`.
   5. In the same bash call as step 4, run `herdr agent start watch-pr<number> --kind omp --pane <pane id> -- --model "$MODEL"`.
   6. Run `herdr agent prompt watch-pr<number> "Use the watchtower skill to watch <pull request URL>. You run in the watch pane."`.
   7. Tell the user the pane ID, the agent name, and the model.
4. Read the pull request once: the title, the body, the author, the head SHA, and the open review threads. Write the goal of the pull request in one sentence. Compare the author with `gh api user --jq .login` to learn whether the user wrote the pull request.
5. Start the poll as a background bash job with `async` and `timeout: 0`:

   ```bash
   python3 "$HOME/.agents/skills/watchtower/scripts/pr_wait.py" wait <owner/repo> <number>
   ```

   On the first run, the script records the IDs of all current items, so the watch starts from now.
6. Tell the user that the watch runs. End the turn.

## Handle a Wake

The job output is one JSON object.

- For `closed`, tell the user that the pull request is merged or closed. Do not start the poll again. Offer to remove the worktree `~/Developer/<repo>-wt-pr<number>` and the local branch that this skill created for the pull request. When no queue task records what this skill created, do not offer the removal. First show that the worktree has no uncommitted change and that each of its commits is on a remote branch. Remove them only after the user's go, with `git worktree remove` without `--force` and `git branch -d`.
- For `error`, show the detail to the user. Start the poll again only when the user says so.
- For `feedback`, do the steps below.

1. Create or update the worktree `~/Developer/<repo>-wt-pr<number>` at the head of the pull request branch. Use `git -C`. Do not change the branch before the user's go. Record in the queue task whether this skill created the worktree and the branch.
2. Load the `ponytail` skill. For each item, state the concern of its author. Check the concern against the code and the goal of the pull request. Then give one verdict:
   - Valid: the requested change is the smallest change that answers the concern.
   - Valid, smaller fix: the concern is real, and a smaller change than the request answers it.
   - Outside the pull request: the request is valid, but it does not serve the goal of the pull request. Offer a follow-up.
   - Not valid.
   - A question.

   Cite the evidence as `file:line`, a test, or a command output.
3. Draft each reply in the first person, per `write-on-the-users-behalf.md`:
   - For an inline comment (`review_comments`), reply in its thread.
   - For a review body or a top-level comment, quote the part that the reply answers. Tag the author with `@<login>`.
   - For a smaller fix, say what the change does and why it answers the concern. Ask whether the reviewer needs the full version.
   - Link each commit as a short SHA. Write each time in ET.
4. Make the fix for each item with a "Valid" or a "Valid, smaller fix" verdict. For a smaller fix, make only the smaller change:
   - On the user's own pull request, make the fix in the worktree with the `ponytail` ladder. Reuse the code that the repo has. Fix the root cause in the shortest diff. Do not refactor nearby code. Do not commit. Run the narrow checks of the repo for the changed code.
   - On another person's pull request, do not change the worktree. Put the proposed change in the draft reply. Use a GitHub `suggestion` block for a change of a few lines. Make a fix, a commit, or a push on that branch only when the user asks for it.
   - A subagent that writes code gets `ponytail-baseline.md` and the `ponytail` skill in its task.
5. Show the table from [Examples](#examples). Show the diff under it when the worktree changed.
6. Record that the user saw the items of this wake. Use the `ack` value from the output of this wake:

   ```bash
   python3 "$HOME/.agents/skills/watchtower/scripts/pr_wait.py" ack <owner/repo> <number> <ack value>
   ```

7. Record the round as dated evidence in the queue task whose `Links` name the pull request. When no task links it, tell the user.
8. Start the poll again, as in step 5 of [Start a Watch](#start-a-watch). End the turn.

## Act on a Go

Each post, commit, and push needs its own explicit go. Agreement with a draft is not a go.

1. Before the first commit of a fix, check and review the worktree diff. Rule 6 of `review-before-commit.md` sets the 100-line limit:
   - For a fix of 100 changed lines or fewer, run `ponytail-review` on the diff in this session. Remove the code that it finds. Then run `adversarial-code-review`.
   - For a larger fix, run `complete-code-review`. It has its own ponytail pass.

   Report each finding and its disposition.
2. On a go to commit, commit in the worktree with a short subject and no body.
3. On a go to push, push the branch.
4. On a go to post a reply, post only the reply that the go names. Then read it back with `gh api`.
   - For an inline comment, post to `repos/<owner/repo>/pulls/<number>/comments/<root id>/replies`. The root ID is `in_reply_to_id` when the item has one. Otherwise, it is the item `id`. GitHub does not accept a reply to a reply.
   - For a quote reply, post to `repos/<owner/repo>/issues/<number>/comments`.

## Stop or Change a Watch

- "Stop watching PR 342": end the background job of that poll.
- "Also watch PR 365": start the steps of [Start a Watch](#start-a-watch) from step 1 for that pull request. Each pull request has its own job and its own seen marker.
- With `--watch`, the user closes the pane to stop all of its watches.

The seen marker of each pull request is `~/.local/state/watchtower/<owner>_<repo>_<number>.json`. Delete it to start a watch from now again.
