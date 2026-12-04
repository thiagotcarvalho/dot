# Reviewer Selection

The review skills `adversarial-code-review`, `review-python-code`, and
`review-names-and-comments`, and the `ponytail-review` and `security-review`
passes of `complete-code-review`, select the reviewer with this file. The
reviewer is a separate agent, never the author.

## Alias Table

`GPT-6.1-Sol` is the default. The runner starts each reviewer in omp, so the
model id is an omp id: the provider, a slash, and the model.

| Alias       | Model id (after `--model`)    | When to use it                                                                                        |
| ----------- | ----------------------------- | ----------------------------------------------------------------------------------------------------- |
| GPT-6.1-Sol | `openai-codex/gpt-6.1-sol`    | This is the default. A Claude model wrote the diff, and the Codex window has room.                    |
| GPT-6-Astra | `openai-codex/gpt-6-astra`    | Only when the user names it. It costs 5 to 10 times more than GPT-6.1-Sol.                            |
| Sonnet-5.5  | `anthropic/claude-sonnet-5-5` | A Codex model wrote the diff. Or the Codex window has no room, and Sonnet 5.5 did not write the diff. |
| Opus-5.5    | `anthropic/claude-opus-5-5`   | The Codex window has no room, and Sonnet 5.5 wrote the diff.                                          |
| Fable-5.1   | `anthropic/claude-fable-5-1`  | Only when the user names it. Its input and output cost 5 times more than Sonnet-5.5.                  |

## Budget Check

All Codex models share one 5-hour limit. A different Codex model does not move
the review to a different quota. It only changes the cost. Run the check before
each Codex reviewer. Keep the first value in `CODEX_USED_BEFORE` for the report.

```bash
RA="$HOME/.agents/skills/review-common/scripts/review_agent.py"
eval "$(python3 "$RA" budget)"          # sets CODEX_USED and CODEX_ROOM
: "${CODEX_USED_BEFORE:=$CODEX_USED}"
```

`CODEX_ROOM=yes` only when less than 60% of the window is used. An empty
`CODEX_USED` means that the usage report failed, and then `CODEX_ROOM=no`.

## Selection Rules

1. If the user names an alias or a model id, use it. If it is a Codex model and
   `CODEX_ROOM=no`, tell the user, and run it only when the user confirms.
2. If the user names no model, test the "When to use it" cases in this order:
   Opus-5.5, Sonnet-5.5. Use the first row whose case matches. If no case
   matches, use GPT-6.1-Sol. The author is usually the agent that runs the
   skill. When omp reaches the Codex limit, it sends Codex work to Sonnet 5.5,
   so a Sonnet 5.5 subagent can also be the author.
3. Reviewers that start together share one budget check. When the check gives
   `CODEX_ROOM=yes`, each of them can use a Codex model. Run the check again
   before a reviewer that starts later.
4. Always pass `--model`, so the reviewer does not take the omp default model.
   Set `MODEL` from the row, and quote it in every command.

The rules choose a reviewer from a different vendor than the author when one
can run. Otherwise, they choose a different model from the author. A reviewer
that uses the same model can miss the same defects. Sonnet-5.5 has the same
list price as GPT-6.1-Sol. Opus-5.5 costs twice as much, so it runs only when
Sonnet 5.5 wrote the diff.

The overlay `scripts/reviewer.yml` turns the omp model fallback off. A quota
limit then fails the reviewer with exit code 2: at once in headless mode, and
after at least 330 seconds in watch mode. Then select another row.
The runner prints the model that ran as `MODEL=<id>`, and warns when it is
not the requested model.

## Report Line

Name the reviewer model from the `MODEL=` line in the report. For a Codex
reviewer, run the budget check again after the review, and give
`CODEX_USED_BEFORE` and the new `CODEX_USED`.

Example: `Reviewer: GPT-6.1-Sol (openai-codex/gpt-6.1-sol). Codex window: 0.31 before, 0.36 after.`
