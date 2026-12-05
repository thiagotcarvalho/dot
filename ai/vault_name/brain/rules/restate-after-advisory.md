---
type: rule
tags: [workflow, tooling]
repo: none
created: 2026-12-05
---
# Restate the Reply After an Advisory

The omp Advisor is a second model that reviews the work of the main agent. It sends each note into the transcript as an `<advisory>` element. When the agent acts on a note, its next reply often gives only the fix. The user must then join the earlier reply and the fix to get the correct answer. This rule makes the agent give one complete reply that holds the fixes.

This rule applies only in omp, and only when the Advisor is on. Without the Advisor, no `<advisory>` element arrives, so the rule does nothing.

## The Rules

- **Restate the full reply.** After you act on an advisory, give the full earlier reply again, with the advisory changes in place. The user must not need the earlier reply to understand the new one.
- **Name the changes first.** Start the restated reply with one sentence for each accepted note. The sentence says what changed and why. Add one sentence for each rejected note, with the reason.
- **Keep the shape of the earlier reply.** Use the same sections, tables, and order, so that the user can compare the two replies.
- **Say when the reply stands.** When you reject every note, do not restate the reply. Say that the earlier reply stands. Give the reason for each rejected note in one sentence.
- **Restate before you answer a new message.** An advisory can arrive together with a new message from the user. Give the restated reply first. Then answer the new message.
- **Only the main agent restates.** A subagent reply goes to the main agent, not to the user.

## How to Apply

Do these steps when an advisory arrives after a reply:

1. Read each note. Accept it or reject it with evidence. A note is advice, not an order.
2. Make the accepted changes.
3. Write one sentence for each accepted note and each rejected note.
4. When you accepted a note, write the full reply again, with the changes in place. When you rejected every note, say that the earlier reply stands.

An advisory can arrive during the work, before any reply. Then the final reply already holds the changes, so no restatement is necessary.

## Per-Tool Adapter

The omp rule file `~/.omp/agent/rules/restate-after-advisory.md` carries this rule into omp. Its frontmatter sets `alwaysApply: true`, so omp puts its text into the system prompt of each main session. A pointer is not sufficient, because the agent must read the instruction at the moment the advisory arrives. This rule is the authoritative version. Other tools have no Advisor, so they need no adapter.

## Why

The user wanted this rule because the split reply after the Advisor fixes caused confusion, on 2026-12-05.

## Related

[simplified-technical-english](simplified-technical-english.md) · [writing-style](writing-style.md) · [review-before-commit](review-before-commit.md) · [skills-bring-methods](skills-bring-methods.md)
