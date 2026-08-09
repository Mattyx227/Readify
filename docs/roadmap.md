# MVP roadmap

## MVP outcome

Deliver a reliable, extensible README-generation workflow that derives claims from bounded,
structured repository evidence. Future repository-intelligence workflows are not MVP commitments.

## Milestone state rules

- Only one milestone is active at a time.
- A milestone is complete only when all documented exit criteria are satisfied.
- Subsequent milestones must not be started speculatively.
- Work outside the active milestone requires an explicit roadmap change or user request.
- Meaningful pipeline advancements run the pinned routine benchmark profile. Completing a
  milestone also requires the milestone profile, including its expected resource-limit case.

## Completed: deterministic local inventory foundation

The current implementation can passively inventory a local directory, apply traversal and size
limits, exclude sensitive or unsafe paths, classify files as text, binary, or unreadable, and emit
stable structured JSON through a CLI. Unit tests cover its main behavior.

This milestone does not include a repository-source model or safe workspace acquisition.

## Active: repository source and safe workspace

Introduce the boundary that turns an allowed repository source into a bounded workspace for the
existing inventory scanner. Acquisition and workspace materialization protect the host while
inventory normalizes workspace contents and controls downstream filesystem access. Keep acquisition
separate from scanning, and never execute repository content.

### First remote acquisition path

The first remote path is a public Git repository cloned over HTTPS without authentication.

The following paths are explicitly deferred and must not be designed or implemented in this
milestone:

- Private repositories.
- SSH sources.
- GitHub CLI authentication.
- Provider-specific authentication.
- Submodule initialization.
- Multiple Git hosting providers.
- Archive-download acquisition.

Exit criteria:

- A small typed representation distinguishes supported repository sources.
- Local inputs and public, unauthenticated Git-over-HTTPS inputs have explicit validation, resource
  limits, and actionable failures.
- Repository content is materialized in an isolated, Readify-owned workspace and passed to the
  existing inventory scanner.
- Cleanup is limited to workspace content created by Readify. The original local repository is
  never modified or deleted.
- Acquisition and workspace materialization are the host-safety boundary; inventory remains the
  normalization and downstream-access boundary.
- Tests cover success, invalid input, limits, cleanup, and malicious or unsafe repository features
  relevant to acquisition.
- The pinned routine benchmark repositories can be materialized at their exact commits and passed
  to inventory without executing repository content; the milestone stress case fails safely at its
  configured limit.
- pytest, Ruff, and mypy pass.

## Subsequent MVP milestones

### 1. Classification

Derive languages, frameworks, build systems, and tooling deterministically from inventory facts.
Exit when results are typed, explainable, and tested against representative repositories.

### 2. Analyzers and evidence bundle

Select focused analyzers based on classification and produce curated structured evidence with
bounded file reads. Exit when downstream code no longer needs unrestricted repository access.

### 3. README planning, generation, and validation

Create an evidence-supported README plan, add an evidence-bounded LLM generator, and validate the
result for required structure and unsupported claims. Exit when the local workflow produces a
reviewable README without silently overwriting source content.

### 4. Optional Git delivery

Add a dry-run-first workflow for branch creation, commit, and pull request creation after local
generation is stable. Exit when all mutations are explicit, recoverable where practical, and
covered by tests.

An API is a possible delivery layer after the local workflow is stable; it is not an active
milestone.

## Strategic context outside the MVP

Normalized repository evidence may later support onboarding, architecture and dependency views,
distributed-system mapping, service relationship discovery, change-impact analysis, ticket or
incident context, and organization-level repository intelligence. These possibilities should not
add scope or abstractions to an MVP milestone unless a present requirement demonstrates the need.
