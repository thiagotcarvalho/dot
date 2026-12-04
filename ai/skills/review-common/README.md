# Review Common

This folder is not a skill. It holds the parts that the three review skills
share: `adversarial-code-review`, `review-python-code`, and
`review-names-and-comments`. Each skill uses these files, and no skill runs
another skill. The `complete-code-review` skill runs all three.

| File | Contents |
| --- | --- |
| [reviewers.md](reviewers.md) | The alias table, the Codex budget check, and the selection rules |
| [scripts/review_agent.py](scripts/review_agent.py) | The reviewer runner: `budget`, `capture`, `start`, `resume`, `close` |
| [scripts/reviewer.yml](scripts/reviewer.yml) | The omp config overlay that limits a reviewer session. See [The Reviewer Session](#the-reviewer-session). |
| [scripts/split-direction.js](scripts/split-direction.js) | The split direction of a watched reviewer pane |

## The Runner

Set the path one time: `RA="$HOME/.agents/skills/review-common/scripts/review_agent.py"`.

| Command | What it does |
| --- | --- |
| `python3 "$RA" budget` | Prints `CODEX_USED` and `CODEX_ROOM`. Use it with `eval`. |
| `python3 "$RA" capture --repo R --out FILE [--base REF \| --since TREE]` | Takes a snapshot tree of the working tree, with the untracked files, and writes a diff. Prints `TREE`, `FROM`, `CHANGED`, and `HAS_PYTHON`. Keep the output and the exit code apart: `CAP="$(python3 "$RA" capture ...)" \|\| exit 1; eval "$CAP"`. A bare `eval "$(...)"` hides a failure. |
| `python3 "$RA" start --run DIR --model M --cwd R --prompt FILE [--watch] [--timeout S]` | Starts a read-only omp reviewer and sends the first prompt. `M` is an omp model id from [reviewers.md](reviewers.md). |
| `python3 "$RA" resume --run DIR --prompt FILE [--timeout S]` | Sends a follow-up prompt to the same reviewer. The reviewer keeps its earlier findings. |
| `python3 "$RA" close --run DIR` | Closes the pane of a watched reviewer, only while the pane still holds that reviewer. A headless reviewer has no pane. |

`capture` diffs from `HEAD` by default. `--base REF` diffs from the merge base
of `REF` and `HEAD`, so the diff holds the branch and the uncommitted edits.
`--since TREE` diffs from an earlier `TREE`, which gives a fix delta. The
snapshot uses a temporary index and does not change the real index. `git add -A`
writes loose objects, and `git gc` removes them later.

`start` and `resume` block until the reviewer replies. Each writes the reply to
`DIR/reply-N.md`, and prints `MODEL=<id>`, `REPLY=<path>`, and then the reply.
Run them as a background job of your agent tool, and do other work while the
reviewer works:

- omp: `bash` with `async: true`, and a `timeout` above the `--timeout` value.
- Claude Code: `Bash` with `run_in_background: true`.

The default `--timeout` is 1800 seconds. The reviewer can read local files
outside `--cwd`, so a prompt can name them. It cannot read a URL or the
contents of a credential folder.

| Exit code | Meaning | What to do |
| --- | --- | --- |
| 0 | The reply is written. | Read the reply. |
| 1 | A usage or setup error, or no Herdr access for `--watch`. | Read the message. Fix the call. |
| 2 | The reviewer failed or is gone, omp ended the turn with an error, or no watched turn was seen. | Read `DIR/stderr-N.log`, the message, or the pane. Start a new reviewer in a new run directory, and close the old pane. |
| 3 | A timeout. | Inspect the reviewer. |

## The Reviewer Session

The runner starts each reviewer in omp. omp selects the model from `--model`.
The reviewed diff is untrusted, so these flags limit the session, in both
modes:

- `--no-tools --tools read,grep,glob`. The reviewer has no tool that writes a
  file or runs a command, so it cannot run `herdr`. `--no-tools` also leaves
  out MCP servers, extensions, and memory. omp has no sandbox, so the tool
  list and the overlay are the only guards. Do not add a tool.
- `--session-id` and `--session-dir DIR/session`. `resume` continues the same
  session, and the session stays out of the user's omp history.
- `--no-title`, and `--config scripts/reviewer.yml`, an overlay that does
  these things:
  - It refuses a URL in the path of `read`, `grep`, and `glob`, also in a
    path list. `read` fetches web pages and resolves `pr://` and other
    internal URLs, so a diff could tell the reviewer to send file text out in
    a URL. A grep pattern can hold a URL.
  - It refuses a path that names a credential folder in the home folder
    (`~/.ssh`, `~/.omp`, and others), also in a path list. A project folder
    such as `<repo>/.claude/` stays readable. `tools.restrictedFolders` also
    covers a symbolic link into these folders. For that case, omp asks the
    user in a watched pane. Herdr cannot see this question, so answer it in
    the pane, or the runner waits until the timeout. A `glob` wildcard such as
    `~/.cod[e]x/*` can still list the file names in these folders, but no
    tool reads their contents.
  - It lets `read` take one path in each call, with no `..` and no double
    quote in it. `restrictedFolders` checks only the first path of a list, so
    a later path could reach a credential folder. A relative path then stays
    below `--cwd`. So give the repository root as `--cwd`. The runner refuses
    `--cwd` set to the home folder or a folder above it. A symbolic link in
    the repository is not checked for a later path of a list.
  - It turns off the model fallback, so a quota limit fails with exit code 2,
    and the reviewer never becomes the author's model.
  - It sets the thinking level to `high`, so no judge model sees the prompt.
    A model id with `:<level>` sets its own level.
  - It turns the advisor off.

omp writes each message of the session to `DIR/session/`. In both modes, the
runner reads the reply and the model that ran from the last message of the
turn. The reply is the exact text of the reviewer. A cut or empty reply fails
with exit code 2.

## Headless Mode

Headless is the default. The runner starts `omp -p` as a child process, and
keeps the session id in `DIR/state.json` for `resume`.

## Watch Mode

`--watch` starts the reviewer in a split Herdr pane, so the user can watch it.
It needs Herdr. The runner checks `HERDR_ENV=1` and a read-only socket query.
A socket error `Operation not permitted` means that you run inside a sandboxed
reviewer pane, not as the author. Then stop, and do not act as the reviewer.

- The pane splits to the right on a landscape monitor, and down on a portrait
  monitor. `split-direction.js` finds the Ghostty window that shows the Herdr
  client. It needs the macOS Automation permission for Ghostty and System
  Events, and the Accessibility permission. When it fails, the split follows
  the shape of the tab area, and the runner prints a warning.
- The runner starts omp with `herdr agent start --kind omp`, with the flags of
  [The Reviewer Session](#the-reviewer-session).
- `--no-tools` loads no extension, so the Herdr state extension of omp does
  not run. Herdr then shows the reviewer as idle during a turn. The runner
  waits on the session file instead. omp can retry a failed request in the
  same turn after up to 300 seconds, and it saves an answer only when the
  answer is complete. So an error message ends the wait only when the session
  and the pane stay the same for 330 seconds.
- The runner sends one pointer line to the file of the prompt. The pointer line
  holds no shell metacharacter, so it fails as one harmless `command not found`
  if it reaches a shell. omp writes a new session file only after the first
  answer, so the runner reads the pane to see if the prompt arrived. When the
  pane does not show it after 10 seconds, the runner sends it again one time.

## The Prompt Ban

Each reviewer prompt must hold this ban: do not run a review skill, split
panes, start agents, or use Herdr. Do not remove it. omp loads the
`AGENTS.md` files, which point the reviewer at the brain rules, and
`review-before-commit.md` tells each agent to run an adversarial review.
Without the ban, the reviewer tries to start its own review.
