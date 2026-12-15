# AI Agent Setup

This file lists my AI coding agents, with their config files, skills, rules, and notes vault.

This folder holds only the files that I wrote or changed. A link points to each tool, skill, and plugin that I installed without a change. A config file name below links to its copy in this folder. The path after it is where the file lives locally.

## herdr

[website](https://herdr.dev/)

herdr is a terminal workspace. Each agent runs in its own herdr pane.

[config.toml](herdr/config.toml): `~/.config/herdr/config.toml`

- The prefix key is `ctrl+a`. The plugin keys are below.

`herdr integration install claude`, `herdr integration install codex`, and `herdr integration install omp` add the herdr hooks. The Claude Code and Codex hooks report the session of each agent to its pane. The omp extension also reports the working, blocked, and idle state. herdr manages these files, so this folder does not copy them:

- `~/.claude/hooks/herdr-agent-state.sh`
- `~/.codex/hooks.json` and `~/.codex/herdr-agent-state.sh`
- `~/.omp/agent/extensions/herdr-omp-agent-state.ts`

### herdr Plugins

[herdr-file-viewer](https://github.com/smarzban/herdr-file-viewer)

- `prefix+f` opens it in a split. `prefix+shift+f` opens it in a tab.

[herdr-reviewr](https://github.com/persiyanov/herdr-reviewr)

- `prefix+r` toggles it.

[herdr-plugin-manager](https://github.com/speardragon/herdr-plugin-manager)

- `prefix+m` opens it.

## omp

[website](https://omp.sh/)

omp is the main coding agent. It uses Claude models and Codex models in different roles.

[config.yml](omp/config.yml): `~/.omp/agent/config.yml`

- Opus 5.5 is the `plan` model. Sonnet 5.5 is the `vision` and `designer` model. GPT-6 models from Codex do the `task`, `advisor`, `smol`, and `slow` roles.
- The `scout` and `sonic` subagents and the `judge` role use Claude Haiku 5.5. The `reviewer` subagent uses GPT-6.1 Sol.
- The config tells omp to continue the work on the other provider when one provider reaches its usage limit.
- My config sets omp to spend a saved Claude or Codex reset without a prompt. This copy leaves out both settings, so omp asks before it spends a reset for the first time.
- This copy leaves out my Auto QA consent, so omp asks each new user before it sends a tool issue report.
- The config turns on automatic omp updates.

[WATCHDOG.md](omp/WATCHDOG.md): `~/.omp/agent/WATCHDOG.md`

- It gives the omp Advisor a process-only job. The Advisor reports ignored instructions, a wrong direction, a claim without proof, and broken rules. The adversarial-code-review skill reviews the diff.

[restate-after-advisory.md](omp/rules/restate-after-advisory.md): `~/.omp/agent/rules/restate-after-advisory.md`

- This always-apply rule tells the main agent what to do after an omp Advisor note. The agent gives its earlier reply again in full, with the fixes in place. The vault rule [restate-after-advisory](vault_name/brain/rules/restate-after-advisory.md) is the authoritative version.

>Roles are subject to change.

### omp Plugins

[superpowers](https://github.com/obra/superpowers)

## Claude Code

[repo](https://github.com/anthropics/claude-code)

[settings.json](claude/settings.json): `~/.claude/settings.json`

- It sets the model, the status line, the plugins, the ASD-STE100 output style, and the herdr session hook. It also turns off some installed skills for Claude Code.

[CLAUDE.md](claude/CLAUDE.md): `~/Developer/CLAUDE.md`

- This file holds the global instructions: the repo boundary, the pointer to the vault, and the ASD-STE100 language standard. `~/.claude/CLAUDE.md` is a link to it.

[ASD-STE100.md](claude/output-styles/ASD-STE100.md): `~/.claude/output-styles/ASD-STE100.md`

- This output style applies the language standard.

### Claude Code Plugins

[claude-hud](https://github.com/jarrodwatts/claude-hud)

- It draws the status line.

[superpowers](https://github.com/obra/superpowers)

## Codex

[repo](https://github.com/openai/codex)

[config.toml](codex/config.toml): `~/.codex/config.toml`

- It sets the model and the plugins. The local file also holds app paths, project trust entries, and a hook trust hash. This copy leaves them out.

[AGENTS.md](codex/AGENTS.md): `~/.codex/AGENTS.md`

- This file holds the global instructions: the pointer to the vault and the ASD-STE100 language standard.

[default.rules](codex/rules/default.rules): `~/.codex/rules/default.rules`

- This file lists the commands that Codex runs without a prompt.

## Obsidian Vault

[vault_name](vault_name/AGENTS.md): `~/Developer/vault_name`

- The vault holds the instructions that all agents follow. Replace `vault_name` with the name of your vault.

The vault has three parts. The [frankenstein](skills/frankenstein/SKILL.md) skill loads all three at the start of a session.

[brain](vault_name/brain/README.md)

- The brain holds the rules and the memory index. Its README lists each rule.
- The rule [frontend-design-sources](vault_name/brain/rules/frontend-design-sources.md) says that a repo's `DESIGN.md` wins over the `impeccable` skill. [Modern Web Guidance](https://github.com/GoogleChrome/modern-web-guidance) is a reliable source of web platform practice. When `DESIGN.md` and Modern Web Guidance conflict, the agent shows the conflict and suggests a `DESIGN.md` edit.

[spine](vault_name/spine/README.md)

- The spine holds the work-product: plans, discovery notes, and runbooks. Its README gives the layout.

[task queue](vault_name/task-queue/README.md)

- The task queue holds one task file for each unit of work, in `Now`, `Next`, `Waiting`, and `Done`.

These copies are generic. My notes, my memory files, and my tasks stay private. The copies use relative Markdown links, so GitHub can show them. Obsidian opens the linked notes too.

[AGENTS.md](agents/AGENTS.md): `~/.agents/AGENTS.md`

- This file points any other agent tool at the vault.

## Skills

All agents read the skills in `~/.agents/skills/`. Claude Code reads them through links in `~/.claude/skills/`.

### My Skills

[adversarial-code-review](skills/adversarial-code-review/SKILL.md)

- A second agent reviews local changes, read-only. The reviewer is an omp session with only the read, grep, and glob tools, and omp selects its model. It runs headless by default. With `--watch`, it runs in a herdr pane. GPT-6.1 Sol is the default reviewer. When 60% or more of the Codex 5-hour window is used, the review moves to a Claude model, unless the user names a Codex model and confirms it. It is the only review for a diff of 100 changed lines or fewer.

[complete-code-review](skills/complete-code-review/SKILL.md)

- It runs adversarial-code-review, review-python-code, review-names-and-comments, a ponytail-review pass for over-engineering, and a security-review pass for exploitable vulnerabilities on one diff at the same time. It merges the findings into one report, with the ponytail cuts apart from the defects. When a Claude model wrote the diff and the Codex window has room, all reviewers use Codex. It sends at most 2 fix deltas to the reviewers. It runs when a change of more than 100 changed lines is ready to commit.
- The security pass needs [security-review](https://github.com/getsentry/skills/tree/main/skills/security-review) from getsentry/skills, installed by the [skills-bring-methods](vault_name/brain/rules/skills-bring-methods.md) rule.

[frankenstein](skills/frankenstein/SKILL.md)

- It loads the vault: the brain, the spine, and the task queue.

[recap](skills/recap/SKILL.md)

- `/recap` summarizes the most recent work of the session in one paragraph.

[review-common](skills/review-common/README.md)

- This folder is not a skill. It holds the parts that the three review skills share: the reviewer selection, [review_agent.py](skills/review-common/scripts/review_agent.py), which starts a headless or watched omp reviewer, and [reviewer.yml](skills/review-common/scripts/reviewer.yml), the omp config overlay of a reviewer. The overlay refuses URLs and reads in credential folders, turns off the model fallback and the advisor, and sets the thinking level.
- A watched reviewer pane opens to the right on a landscape monitor and below on a portrait monitor. [split-direction.js](skills/review-common/scripts/split-direction.js) finds the monitor of the Ghostty window that runs herdr. It needs the macOS Automation permission for Ghostty and System Events, and the Accessibility permission.

[review-names-and-comments](skills/review-names-and-comments/SKILL.md)

- A second agent reviews names, comments, docstrings, and test names against the rules in the vault. The author then fixes the findings. It runs headless by default, and in a herdr pane with `--watch`.

[watchtower](skills/watchtower/SKILL.md)

- "Watch PR 7" starts a watch on any pull request, the user's own or another person's. A poll script waits with no model tokens. It wakes the agent for a new review or comment by another person, when the pull request closes, or after repeated read failures.
- The agent checks each comment against the code and the goal of the pull request. With the ponytail skill, it answers each request with the smallest change that serves that goal. It can answer "valid, smaller fix" or "outside the pull request".
- On the user's own pull request, it drafts the reply and the fix. On another person's pull request, it drafts the reply with the proposed change and does not touch the branch. It waits for a go before each post, commit, or push. It runs in the current session by default, and in a herdr pane with `--watch`. The watch agent uses GPT-6.1-Sol when the Codex window has room, and Sonnet-5.5 otherwise.
- Before the first commit of a fix of 100 changed lines or fewer, the agent runs ponytail-review on its own diff, then adversarial-code-review. For a larger fix, it runs complete-code-review.
- When the pull request closes, the agent offers to remove the worktree and the local branch that it created for the review. It removes them only after a go.

### Altered Skills

[ponytail](skills/ponytail/SKILL.md), [ponytail-audit](skills/ponytail-audit/SKILL.md), [ponytail-debt](skills/ponytail-debt/SKILL.md), [ponytail-review](skills/ponytail-review/SKILL.md)

- These are trimmed copies of [ponytail](https://github.com/DietrichGebert/ponytail) by DietrichGebert, under the [MIT license](skills/licenses/ponytail-LICENSE.txt).

[improve-codebase-architecture](skills/improve-codebase-architecture/SKILL.md)

- This is a copy of the skill from [mattpocock/skills](https://github.com/mattpocock/skills) by Matt Pocock, under the [MIT license](skills/licenses/mattpocock-skills-LICENSE.txt).

[review-python-code](skills/review-python-code/SKILL.md)

- It adapts `python-code-review` and `review-verification-protocol` from [beagle](https://github.com/existential-birds/beagle) by Existential Birds, LLC, under the [Apache-2.0 license](skills/licenses/beagle-LICENSE.txt). I changed it to follow my house rules.
- A second agent runs the review, headless by default, and in a herdr pane with `--watch`. Names and comments are not part of this review.

### Installed Skills

I installed these skills without a change, before the [skills-bring-methods](vault_name/brain/rules/skills-bring-methods.md) rule. A new install follows that rule.

[mattpocock/skills](https://github.com/mattpocock/skills)

- diagnose, grill-me, handoff, prototype, tdd, teach, write-a-skill, zoom-out

[vercel-labs/skills](https://github.com/vercel-labs/skills)

- find-skills

[herdrdev/herdr](https://github.com/herdrdev/herdr)

- herdr

[fireworks-tech-graph](https://github.com/yizhiyanhua-ai/fireworks-tech-graph)

- It is a git clone in `~/.local/share/agent-skills/`, with a link in `~/.agents/skills/`.
