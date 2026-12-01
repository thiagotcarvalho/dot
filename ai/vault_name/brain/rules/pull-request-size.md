---
type: rule
tags: [git, workflow]
repo: none
created: 2026-10-09
---
# Pull Request Topics and Stacks

A reviewer must understand the business context and the code of each pull request. The topic of a pull request is more important than its size. A pull request about one topic tells one story, also when it is large. A pull request about several topics does too much. This rule also sorts each pull request as breaking or non-breaking. The user uses that mark to decide whether the pull request needs a review by another person before the merge. It also sets the standard for a stack of pull requests.

## The Rules

### Topic

- **One topic goes in one pull request.** Keep a change in a single pull request, also when the work has several parts. A story of more than 5 topics is the one exception, as the Stacks section states.
- **A pull request with several topics does too much.** Split it into one pull request for each topic. A story of more than 5 topics is the one exception.
- **Size does not limit a pull request.** A large pull request about one topic is acceptable. Do not split one topic because of its size. Split one topic only when the user asks for it.
- **A refactor or a move is a different topic.** A pull request that changes behavior does not also refactor or move code. The refactor or the move goes in its own pull request. A mechanical change, such as a file move, a formatter run, or a rename by a tool, holds no other change.
- **New code merges with its first caller.** A new function or API is in the same pull request as the first code that uses it.
- **No pull request uses a temporary shim.** A shim is temporary code that keeps the checks green until a later pull request removes it. Each pull request passes the repo checks on its own, without a shim. When a pull request needs a shim, it is not ready. Change the order or the boundaries of the pull requests.
- **Plan the pull requests before you write code.** List each topic, its pull request, and its breaking mark. Put the list in the plan of the scope.

### Breaking and Non-Breaking

- **Give each pull request a breaking mark or a non-breaking mark.** The mark tells the user whether the pull request needs a review by another person before the merge.
- **A non-breaking pull request is easy to undo.** A quick revert undoes it fully. For example, a UI change that a quick revert undoes fully is non-breaking.
- **A breaking pull request is not easy to undo.** A quick revert does not undo it fully. For example, a change to how the app writes to its database is breaking.
- **One breaking change makes the pull request breaking.** When you are not sure, give the pull request the breaking mark.
- **A breaking pull request needs a review by another person before the merge.** A non-breaking pull request can merge without that review, but only when the user decides so.
- **Only the user decides to merge without a review.** An agent never decides that a pull request merges without a review. An agent bypasses a branch protection, a ruleset, or a required review only after the user explicitly authorizes that bypass.

The mark does not change two gates. [review-before-commit](review-before-commit.md) still applies to each commit, also for a non-breaking pull request. [explicit-go-for-outward-actions](explicit-go-for-outward-actions.md) still applies to each merge.

### Stacks

- **A stack holds different topics that depend on each other.** One topic is one pull request, not a stack. A stack tells one story. Each pull request in it is one topic. A story of more than 5 topics is the one exception. A reviewer reads the stack from the bottom to the top. Each pull request makes sense without the pull requests above it.
- **A stack holds at most 5 pull requests.** Prefer a smaller stack of larger pull requests to a larger stack of smaller pull requests. When a story has more than 5 topics, combine the closest topics into one pull request. Do not combine a refactor or a move with another topic. Split the story into several stacks only when that is not enough. Open each later stack after the stack before it merges.
- **A stack does not delete or rewrite its own code.** No pull request in a stack deletes or rewrites code that an earlier pull request in the same stack added. That code is wasted work for the author and for the reviewer. Write each line in its final form in the pull request that adds it.
- **A stack does not improve code that it deletes.** When a stack removes a line or a piece of logic, no earlier pull request in the stack optimizes that line or that logic first.

### Description

- **Each pull request states the what and the why.** The description says what the change does. It also says why the change is necessary. The code shows how.
- **Each pull request states its breaking mark.** Put the mark in the risk section of the template. When the template has no risk section, put the mark in the summary.
- **A replacement states what the deleted code did.** When a pull request deletes code and adds code that does the same job, the description lists each job of the deleted code. For each job, it says where the job now lives, or it says that the pull request stops the job on purpose.
- **The description is short.** It says what changes in one sentence and why in one sentence. It gives each behavior change in one line, with at most 5 lines. It does not explain how the code works or list the commits, because the diff shows them. It holds at most one example, and only for output that people see.
- **The repo template sets the sections.** The description adds no section of its own. When the repo has no template, use these sections: Summary, Changes, and Validation. Add a Deploy section only when an operator must act.
- **The description gives no test counts.** The validation lists the commands that passed. Test counts change on every rebase, and CI shows its own results.

## How to Apply

### Check the Topics

```bash
git -C <repo> diff --stat <base>...<head>
```

For a pull request in a stack, `<base>` is the branch directly below it. For each changed file, name the topic that it serves. When the files serve more than one topic, split the pull request into one pull request for each topic. A story of more than 5 topics is the one exception. A refactor or a move is always its own topic.

### Choose the Mark

Ask one question: can a quick revert undo this change fully? When the answer is yes, the pull request is non-breaking. When the answer is no, or when you are not sure, the pull request is breaking.

### Check the Stack

Before you offer a stack, compare two numbers:

1. For each pull request, run `git -C <repo> diff --shortstat <base>...<head>`. Add the insertions and the deletions of all the pull requests.
2. Run `git -C <repo> diff --shortstat <trunk>...<top>`, where `<top>` is the branch of the last pull request. Add its insertions and its deletions.

When the first number is larger, the stack changes some lines more than once. Read the diff of each pull request to find those lines. When a later pull request deletes or rewrites a line from an earlier one, change the earlier pull request. Restack the branches above it. Then measure again.

### Write the Description

Write the description for a reviewer who does not know the context:

- **What.** State the change in behavior in one sentence.
- **Why.** State the problem or the business need that the change solves.
- **Mark.** State whether the pull request is breaking, as [Description](#description) states.
- **Replaced jobs.** For a replacement, list the jobs of the deleted code, as [Description](#description) states.

Put the reasoning in the description itself. Do not cite a vault note, per [vault-is-not-a-repo](vault-is-not-a-repo.md). Use the pull request template of the repo for the layout.

## Why

The user wanted this rule because AI-written pull requests became too large for a careful human review, on 2026-10-09. On 2026-12-01, the user put the topic and the breaking mark above the size, because one topic tells one story at any size.

## Related

[git-conventions](git-conventions.md) · [review-before-commit](review-before-commit.md) · [vault-is-not-a-repo](vault-is-not-a-repo.md) · [explicit-go-for-outward-actions](explicit-go-for-outward-actions.md) · [state-the-problem](state-the-problem.md)
