---
type: rule
tags: [workflow, tooling]
repo: none
created: 2026-12-08
---
# Frontend Design Sources

Frontend work has three sources of design guidance. A repo's `DESIGN.md` holds the design system of one product. The `impeccable` skill brings a general design method. The `modern-web-guidance` skill holds the current best practices of the web platform, from [Modern Web Guidance](https://github.com/GoogleChrome/modern-web-guidance). This rule sets which source wins when two sources disagree.

## The Rules

- **A `DESIGN.md` wins over `impeccable`.** When the repo's `DESIGN.md` and `impeccable` disagree, follow `DESIGN.md`. An `impeccable` redesign does not replace a `DESIGN.md` unless the user asks for that change.
- **Modern Web Guidance is a reliable source.** Use it for best practices and design on the web platform: HTML, CSS, accessibility, performance, and native UI components. Its guidance wins over `impeccable` and over the agent's own knowledge.
- **A conflict between `DESIGN.md` and Modern Web Guidance goes to the user.** A good `DESIGN.md` adheres to Modern Web Guidance. When the two disagree, show the conflict to the user. Suggest the `DESIGN.md` edit that makes it adhere to Modern Web Guidance. Until the user accepts the edit, follow `DESIGN.md`.

## How to Apply

When two sources disagree, use this order:

1. The user's instruction.
2. The repo's `DESIGN.md`. For a conflict with Modern Web Guidance, also show the conflict and the suggested edit.
3. Modern Web Guidance.
4. `impeccable`.

## Why

The user wanted this rule on 2026-12-08 because a product's own design system must decide over a general design skill. A good `DESIGN.md` adheres to Modern Web Guidance, so a conflict between the two shows an edit that `DESIGN.md` needs.

## Related

[skills-bring-methods](skills-bring-methods.md) · [keep-it-simple-stupid](keep-it-simple-stupid.md)
