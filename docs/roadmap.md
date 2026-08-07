# MVP roadmap

## MVP outcome

Deliver a reliable, extensible README-generation workflow that derives claims from bounded,
structured repository evidence. Future repository-intelligence workflows are not MVP commitments.

## Completed: deterministic local inventory foundation

The current implementation can passively inventory a local directory, apply traversal and size
limits, exclude sensitive or unsafe paths, classify files as text, binary, or unreadable, and emit
stable structured JSON through a CLI. Unit tests cover its main behavior.

This milestone does not include a repository-source model or safe workspace acquisition.

## Active: repository source and safe workspace

Introduce the boundary that turns an allowed repository source into a bounded workspace for the
existing inventory scanner. Keep acquisition separate from scanning, and never execute repository
content.

Exit criteria:

- A small typed representation distinguishes supported repository sources.
- Local inputs and the first supported remote acquisition path have explicit validation, resource
  limits, and actionable failures.
- Repository content is materialized in an isolated, Readify-owned workspace and passed to the
  existing inventory scanner.
- Cleanup is limited to workspace content created by Readify. The original local repository is
  never modified or deleted.
- Tests cover success, invalid input, limits, cleanup, and malicious or unsafe repository features
  relevant to acquisition.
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
