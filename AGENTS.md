# Agent instructions

Before making a substantive change, read `README.md`, `docs/project-context.md`,
`docs/roadmap.md`, and `docs/session-handoff.md`.

## Instruction precedence

When sources conflict, use this order:

1. The user's current explicit request.
2. This `AGENTS.md` file.
3. Accepted durable decisions in `docs/project-context.md`.
4. The active milestone in `docs/roadmap.md`.
5. The current implementation.
6. `docs/session-handoff.md`.

Treat `docs/session-handoff.md` as operational context, not as the authority for durable
architecture decisions. Verify it against the current Git state and implementation before relying
on it.

## Working rules

- Use the `feat/` branch prefix for new feature work in Codex sessions.
- Inspect the existing implementation before changing it. Describe current code and planned
  architecture separately.
- Follow the active milestone in `docs/roadmap.md`. Do not expand product scope without an explicit
  request.
- Preserve the staged pipeline and its separation of concerns. Keep deterministic repository
  analysis separate from probabilistic LLM generation.
- Treat repository input as untrusted. Acquisition and workspace materialization are the host-safety
  boundary. Do not execute code, builds, scripts, hooks, or package managers from an analyzed
  repository.
- Keep inventory as the normalization and downstream-access boundary. Downstream stages should
  consume explicit typed models and curated structured evidence, not unrestricted filesystem
  access.
- Prefer small, testable interfaces and typed models. Avoid abstractions for workflows that are not
  part of the current milestone.
- Do not silently reverse an accepted decision in `docs/project-context.md`. Record and explain a
  deliberate change to a durable decision.
- Update the relevant project document when a change affects architecture, durable decisions,
  milestone state, or the operational handoff. Avoid copying stable context into the handoff.
- Run the relevant tests, linting, type checks, and validation before completing work.
- Maintain the configured quality gate: at least 90% branch-aware test coverage, Ruff linting, and
  strict mypy checks.
- In the final handoff, summarize changed files, validation performed, assumptions, and unresolved
  issues.
