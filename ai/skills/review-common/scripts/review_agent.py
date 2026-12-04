#!/usr/bin/env python3
"""Run a read-only code reviewer for the review skills.

The reviewer is an omp session with only the read, grep, and glob tools. omp
selects the model. The reviewer runs headless by default. With --watch it runs
in a split Herdr pane, so the user can watch it. Each turn blocks until the
reviewer replies, and writes the reply to a file in the run directory.

Commands:
  budget   Print CODEX_USED and CODEX_ROOM for the Codex 5-hour window.
  capture  Snapshot the working tree and write a diff. Print TREE, FROM, CHANGED.
  start    Start a reviewer in a run directory and send the first prompt.
  resume   Send a follow-up prompt to the reviewer of a run directory.
  close    Close the Herdr pane of a watched reviewer.

Exit codes: 0 reply written, 1 usage or setup error, 2 reviewer failed or gone,
3 timeout.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
CODEX_LIMIT = 0.60
DEFAULT_TIMEOUT_SECONDS = 1800
SHELL_READY_ATTEMPTS = 10
PROMPT_START_SECONDS = 10
# omp waits up to retry.maxDelayMs (300 s) before it retries a failed request.
ERROR_SETTLE_SECONDS = 330
STOP_GRACE_SECONDS = 10
POINTER_START = "You are a read-only code reviewer"
POINTER_PATH_PATTERN = re.compile(r"[A-Za-z0-9/._-]+")


def reviewer_flags(state: RunState) -> list[str]:
    """Return the omp flags that make the session a read-only reviewer.

    --no-tools leaves out MCP servers, extensions, and memory. The overlay limits
    the session further; the README lists how. The session lives in the run
    directory, out of the user's history.
    """
    return ["--model", state.data["model"], "--session-id", state.data["session"],
            "--session-dir", str(state.run_dir / "session"),
            "--no-tools", "--tools", "read,grep,glob", "--no-title",
            "--config", str(SCRIPTS_DIR / "reviewer.yml")]


class ReviewError(Exception):
    def __init__(self, message: str, exit_code: int = 1) -> None:
        super().__init__(message)
        self.exit_code = exit_code


def run(cmd: list[str], **kwargs) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, **kwargs)


def git(repo: str, *args: str, env: dict[str, str] | None = None) -> str:
    result = run(["git", "-C", repo, *args], env=env)
    if result.returncode != 0:
        raise ReviewError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def cmd_budget(_: argparse.Namespace) -> None:
    run(["omp", "usage", "invalidate", "--provider", "openai-codex"])
    result = run(["omp", "usage", "--provider", "openai-codex", "--json"])
    used = None
    if result.returncode == 0:
        try:
            fractions = [
                float(limit["amount"]["usedFraction"])
                for report in json.loads(result.stdout).get("reports", [])
                for limit in report.get("limits", [])
                if limit.get("id") == "openai-codex:primary"
            ]
            used = max(fractions) if fractions else None
        except (ValueError, KeyError, TypeError):
            used = None
    if used is None:
        print("budget check failed: no Codex usage report, so the window has no room", file=sys.stderr)
    room = used is not None and used < CODEX_LIMIT
    print(f"CODEX_USED={'' if used is None else used}")
    print(f"CODEX_ROOM={'yes' if room else 'no'}")


def snapshot(repo: str) -> tuple[str, str]:
    """Return (seed, tree): a tree of the whole working tree, untracked files included.

    The snapshot starts from HEAD, so a tracked file that matches an ignore rule
    stays in it. It uses a temporary index and never changes the real index.
    """
    if run(["git", "-C", repo, "rev-parse", "--verify", "-q", "HEAD"]).returncode == 0:
        seed = git(repo, "rev-parse", "HEAD")
    else:
        seed = git(repo, "hash-object", "-w", "-t", "tree", "/dev/null")
    with tempfile.TemporaryDirectory(prefix="review-snap-") as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(tmp) / "index")}
        git(repo, "read-tree", seed, env=env)
        git(repo, "add", "-A", env=env)
        tree = git(repo, "write-tree", env=env)
    return seed, tree


def count_changed_lines(diff: str) -> int:
    return sum(
        1
        for line in diff.splitlines()
        if line.startswith(("+", "-")) and not line.startswith(("+++ ", "--- "))
    )


def cmd_capture(args: argparse.Namespace) -> None:
    repo = git(args.repo, "rev-parse", "--show-toplevel")
    seed, tree = snapshot(repo)
    if args.since:
        diff_from = args.since
    elif args.base:
        diff_from = git(repo, "merge-base", args.base, "HEAD")
    else:
        diff_from = seed
    # Fixed flags, so a user diff setting cannot change the prefixes or add color.
    diff = run(["git", "-C", repo, "diff", "--no-color", "--no-ext-diff", "--no-textconv", "--no-relative",
                "--src-prefix=a/", "--dst-prefix=b/", diff_from, tree])
    if diff.returncode != 0:
        raise ReviewError(f"git diff failed: {diff.stderr.strip()}")
    # Deleted files do not count: a diff that only removes Python code has nothing to review.
    names = run(["git", "-C", repo, "diff", "--name-only", "-z", "--no-relative", "--diff-filter=d",
                 diff_from, tree])
    if names.returncode != 0:
        raise ReviewError(f"git diff --name-only failed: {names.stderr.strip()}")
    has_python = any(name.endswith(".py") for name in names.stdout.split("\0"))
    Path(args.out).write_text(diff.stdout)
    print(f"TREE={tree}")
    print(f"FROM={diff_from}")
    print(f"CHANGED={count_changed_lines(diff.stdout)}")
    print(f"HAS_PYTHON={'yes' if has_python else 'no'}")


class RunState:
    """The state of one reviewer, kept in <run>/state.json."""

    def __init__(self, run_dir: Path) -> None:
        self.run_dir = run_dir
        self.path = run_dir / "state.json"
        self.data: dict = json.loads(self.path.read_text()) if self.path.exists() else {}

    def save(self) -> None:
        self.path.write_text(json.dumps(self.data, indent=2) + "\n")

    def next_reply_path(self) -> Path:
        turn = self.data.get("turns", 0)
        return self.run_dir / f"reply-{turn}.md"


def run_headless_turn(state: RunState, prompt: Path, timeout: int) -> str:
    turn = state.data.get("turns", 0)
    stdout_path = state.run_dir / f"output-{turn}.txt"
    stderr_path = state.run_dir / f"stderr-{turn}.log"
    turn_start = len(session_messages(state))
    cmd = ["omp", "-p", *reviewer_flags(state)]
    with open(prompt, "rb") as stdin, open(stdout_path, "wb") as stdout, open(stderr_path, "wb") as stderr:
        process = subprocess.Popen(cmd, cwd=state.data["cwd"], stdin=stdin,
                                   stdout=stdout, stderr=stderr, start_new_session=True)
        returncode = wait_for_reviewer(process, timeout, stderr_path)
    if returncode != 0:
        raise ReviewError(f"the reviewer exited with code {returncode}; see {stderr_path}", 2)
    end = turn_end(session_messages(state)[turn_start:])
    if end is None:
        raise ReviewError(f"omp wrote no reply; see {stdout_path}", 2)
    return reply_of(end, state)


def session_messages(state: RunState) -> list[dict]:
    """Return the messages of the reviewer session, in order.

    omp appends to the file while a turn runs, so the last line can be incomplete.
    It writes a new session to disk only after the first assistant message.
    """
    files = list((state.run_dir / "session").glob(f"*{state.data['session']}.jsonl"))
    if not files:
        return []
    messages = []
    # Bytes, so a read that ends inside a character fails in json.loads, not in the decode.
    # Not splitlines(): JSON text can hold U+2028, and splitlines() splits a line there.
    for line in files[0].read_bytes().split(b"\n"):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if entry.get("type") == "message":
            messages.append(entry["message"])
    return messages


def turn_end(messages: list[dict]) -> dict | None:
    """Return the last message when it can end a turn: an assistant message that calls no tool."""
    last = messages[-1] if messages else {}
    if last.get("role") == "assistant" and last.get("stopReason") != "toolUse":
        return last
    return None


def failed(message: dict | None) -> bool:
    return message is not None and message.get("stopReason") in ("error", "aborted")


def reply_of(message: dict, state: RunState) -> str:
    if failed(message):
        detail = message.get("errorMessage") or message["stopReason"]
        raise ReviewError(f"omp ended the turn with an error: {detail}; see {state.run_dir / 'session'}", 2)
    reply = "".join(part.get("text", "") for part in message["content"] if part.get("type") == "text")
    if message.get("stopReason") != "stop" or not reply.strip():
        raise ReviewError(f"the reply is cut or empty (stop reason {message.get('stopReason')}); "
                          f"see {state.run_dir / 'session'}", 2)
    state.data["model_used"] = f"{message.get('provider')}/{message.get('model')}"
    return reply


def wait_for_reviewer(process: subprocess.Popen, timeout: int, stderr_path: Path) -> int:
    """Wait for the reviewer. Stop its process group on a timeout, and when this runner is stopped.

    The reviewer runs in its own process group, so that a stop reaches each child
    process. A runner that dies with SIGKILL cannot stop the group.
    """

    def stop_and_exit(signum: int, _frame: object) -> None:
        stop_process_group(process)
        sys.exit(128 + signum)

    stop_signals = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)
    previous = {signum: signal.signal(signum, stop_and_exit) for signum in stop_signals}
    try:
        return process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        stop_process_group(process)
        raise ReviewError(f"the reviewer gave no reply in {timeout} s; see {stderr_path}", 3) from None
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)


def stop_process_group(process: subprocess.Popen) -> None:
    """Send SIGTERM to the group, and then SIGKILL to each process that is still in it.

    The group leader can exit before a child does, so SIGKILL goes to the group
    after the grace period also when the leader is gone.
    """
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=STOP_GRACE_SECONDS)
    except subprocess.TimeoutExpired:
        pass
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        return
    process.wait()


def herdr(*args: str) -> subprocess.CompletedProcess[str]:
    return run(["herdr", *args])


def herdr_json(*args: str) -> dict:
    result = herdr(*args)
    if result.returncode != 0:
        raise ReviewError(f"herdr {' '.join(args)} failed: {(result.stderr or result.stdout).strip()}")
    return json.loads(result.stdout)


def check_inside_herdr() -> None:
    if os.environ.get("HERDR_ENV") != "1":
        raise ReviewError("--watch needs Herdr, and this agent does not run inside Herdr")
    current = herdr("pane", "current", "--current")
    if current.returncode != 0:
        detail = (current.stderr or current.stdout).strip()
        if "Operation not permitted" in detail:
            raise ReviewError("the Herdr socket is blocked: you are a sandboxed reviewer, not the author. Stop.")
        raise ReviewError(f"no Herdr socket access: {detail}")


def split_direction() -> str:
    script = SCRIPTS_DIR / "split-direction.js"
    result = run(["osascript", "-l", "JavaScript", str(script)])
    direction = result.stdout.strip()
    if result.returncode == 0 and direction in ("right", "down"):
        return direction
    area = herdr_json("pane", "layout", "--current")["result"]["layout"]["area"]
    direction = "right" if area["width"] >= 2 * area["height"] else "down"
    print(f"The monitor is unknown, so the split follows the tab shape: {direction}", file=sys.stderr)
    return direction


def pane_exists(pane_id: str) -> bool:
    return herdr("pane", "get", pane_id).returncode == 0


def agent_exists(name: str) -> bool:
    return herdr("agent", "get", name).returncode == 0


def start_watched_reviewer(state: RunState) -> None:
    data = state.data
    check_inside_herdr()
    created_pane = False
    if not (data.get("pane") and pane_exists(data["pane"])):
        split = herdr_json("pane", "split", "--current", "--direction", split_direction(),
                           "--cwd", data["cwd"], "--no-focus")
        data["pane"] = split["result"]["pane"]["pane_id"]
        created_pane = True
    data["name"] = "reviewer-" + data["pane"].replace(":", "-").lower()
    state.save()

    # A new pane needs a moment before its shell prompt is available.
    for _ in range(SHELL_READY_ATTEMPTS):
        started = herdr("agent", "start", data["name"], "--kind", "omp", "--pane", data["pane"],
                        "--", *reviewer_flags(state))
        if "agent_pane_busy" not in started.stderr + started.stdout:
            break
        time.sleep(1)
    if started.returncode != 0:
        if created_pane:
            herdr("pane", "close", data["pane"])
            data.pop("pane", None)
            state.save()
        raise ReviewError(f"herdr agent start failed: {(started.stderr or started.stdout).strip()}", 2)


def pointer_line(prompt: Path) -> str:
    """Return the one line that points a watched reviewer to its prompt file.

    If the line reaches a shell, it fails as one harmless "command not found",
    so the path must hold no shell metacharacter.
    """
    prompt_path = str(prompt.resolve())
    if not POINTER_PATH_PATTERN.fullmatch(prompt_path):
        raise ReviewError(f"the prompt path holds a character that is not safe in a pointer line: {prompt_path}")
    return (f"{POINTER_START} and not the author. Do not run a review skill, "
            f"split panes, start agents, or use Herdr. Read {prompt_path} and follow it.")


def run_watched_turn(state: RunState, prompt: Path, timeout: int) -> str:
    """Send the pointer line, and wait for the end of the turn in the session file.

    --no-tools loads no extension, so the Herdr state extension of omp does not
    run, and Herdr cannot report when the turn ends. omp can retry a failed
    request in the same turn, and it saves the answer only when the answer is
    complete. So an error message ends the wait only when neither the session
    nor the pane changes for ERROR_SETTLE_SECONDS.
    """
    name = state.data["name"]
    send = ("agent", "prompt", name, pointer_line(prompt))
    turn_start = len(session_messages(state))
    herdr(*send)
    resent = False
    failure = (0, 0.0, "")  # message count, time, and pane text at the last change after an error
    start_deadline = time.monotonic() + PROMPT_START_SECONDS
    deadline = time.monotonic() + timeout
    while True:
        messages = session_messages(state)[turn_start:]
        end = turn_end(messages)
        if end is not None and not failed(end):
            return reply_of(end, state)
        screen = pane_text(name) if failed(end) else ""
        if failed(end) and (failure[0], failure[2]) != (len(messages), screen):
            failure = (len(messages), time.monotonic(), screen)
        now = time.monotonic()
        if failed(end) and (now - failure[1] >= ERROR_SETTLE_SECONDS or now >= deadline):
            return reply_of(end, state)
        if now >= deadline:
            raise ReviewError(f"the reviewer gave no reply in {timeout} s; read it with `herdr agent read {name}`", 3)
        if not agent_exists(name):
            raise ReviewError("the reviewer is gone; start a new reviewer", 2)
        # A prompt sent while omp starts can be lost, so send it again one time. The
        # session file can stay empty during a long first answer, so the pane decides.
        lost = not messages and time.monotonic() >= start_deadline and not prompt_on_screen(name, prompt)
        if lost and resent:
            raise ReviewError(f"no turn was seen; read the pane with `herdr agent read {name}`", 2)
        if lost:
            herdr(*send)
            resent = True
            start_deadline = time.monotonic() + PROMPT_START_SECONDS
        time.sleep(1)


def pane_text(name: str) -> str:
    return herdr("agent", "read", name, "--source", "recent-unwrapped", "--lines", "200").stdout


def prompt_on_screen(name: str, prompt: Path) -> bool:
    """Return True when the pane shows the prompt path. omp wraps long lines, so whitespace is ignored."""
    return str(prompt.resolve()) in "".join(pane_text(name).split())


def check_prompt(prompt: Path, watch: bool) -> None:
    if not prompt.is_file():
        raise ReviewError(f"no prompt file: {prompt}")
    if watch:
        pointer_line(prompt)


def run_turn(state: RunState, prompt: Path, timeout: int) -> None:
    if state.data["watch"]:
        reply = run_watched_turn(state, prompt, timeout)
    else:
        reply = run_headless_turn(state, prompt, timeout)
    reply_path = state.next_reply_path()
    reply_path.write_text(reply)
    state.data["turns"] = state.data.get("turns", 0) + 1
    state.save()
    requested = state.data["model"].split(":")[0]
    if state.data["model_used"] != requested:
        print(f"review_agent: omp ran {state.data['model_used']}, not {requested}", file=sys.stderr)
    print(f"MODEL={state.data['model_used']}")
    print(f"REPLY={reply_path}")
    print(reply)


def cmd_start(args: argparse.Namespace) -> None:
    check_prompt(Path(args.prompt), args.watch)
    # A relative path from the home folder or above it can reach a credential folder.
    if Path.home().resolve().is_relative_to(Path(args.cwd).resolve()):
        raise ReviewError("--cwd holds the home folder; give the repository root")
    run_dir = Path(args.run).resolve()
    run_dir.mkdir(parents=True, exist_ok=True)
    state = RunState(run_dir)
    if state.data.get("turns"):
        raise ReviewError(f"{run_dir} already has a reviewer; use resume")
    state.data.update(model=args.model, cwd=str(Path(args.cwd).resolve()), watch=args.watch,
                      session=str(uuid.uuid4()))
    state.save()
    if args.watch:
        start_watched_reviewer(state)
    run_turn(state, Path(args.prompt), args.timeout)


def cmd_resume(args: argparse.Namespace) -> None:
    state = RunState(Path(args.run).resolve())
    if not state.data.get("turns"):
        raise ReviewError(f"{args.run} has no reviewer; use start")
    if "kind" in state.data or not state.data.get("session"):
        raise ReviewError(f"{args.run} was started by an older runner; start a new reviewer", 2)
    check_prompt(Path(args.prompt), state.data["watch"])
    run_turn(state, Path(args.prompt), args.timeout)


def cmd_close(args: argparse.Namespace) -> None:
    state = RunState(Path(args.run).resolve())
    pane = state.data.get("pane")
    if not state.data.get("watch") or not pane:
        print("a headless reviewer has no pane to close")
        return
    # Close the pane only while it still holds this reviewer, never a reused pane id.
    agent = herdr("agent", "get", state.data["name"])
    if agent.returncode != 0 or json.loads(agent.stdout)["result"]["agent"]["pane_id"] != pane:
        print(f"pane {pane} no longer holds reviewer {state.data['name']}; close it yourself if it is yours")
        return
    herdr_json("pane", "close", pane)
    print(f"closed pane {pane}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("budget").set_defaults(func=cmd_budget)

    capture = commands.add_parser("capture")
    capture.add_argument("--repo", required=True)
    capture.add_argument("--out", required=True)
    origin = capture.add_mutually_exclusive_group()
    origin.add_argument("--base", help="diff from the merge base of this ref and HEAD")
    origin.add_argument("--since", help="diff from this earlier TREE (a fix delta)")
    capture.set_defaults(func=cmd_capture)

    start = commands.add_parser("start")
    start.add_argument("--run", required=True)
    start.add_argument("--model", required=True, help="an omp model id, for example openai-codex/gpt-6.1-sol")
    start.add_argument("--cwd", required=True)
    start.add_argument("--prompt", required=True)
    start.add_argument("--watch", action="store_true")
    start.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_SECONDS)
    start.set_defaults(func=cmd_start)

    resume = commands.add_parser("resume")
    resume.add_argument("--run", required=True)
    resume.add_argument("--prompt", required=True)
    resume.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_SECONDS)
    resume.set_defaults(func=cmd_resume)

    close = commands.add_parser("close")
    close.add_argument("--run", required=True)
    close.set_defaults(func=cmd_close)

    args = parser.parse_args()
    if getattr(args, "model", None) == "":
        parser.error("--model is empty; resolve the reviewer first")
    try:
        args.func(args)
    except ReviewError as error:
        print(f"review_agent: {error}", file=sys.stderr)
        sys.exit(error.exit_code)


if __name__ == "__main__":
    main()
