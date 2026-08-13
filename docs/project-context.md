# Project context

## Purpose and scope

Readify is building an evidence-driven workflow for generating or updating repository README
files. The installed distribution, Python package, module entry point, and CLI are all named
`readify`.

The MVP boundary is a reliable local workflow that accepts a repository source, creates a safe
workspace, inventories and classifies the repository, collects structured evidence, plans and
generates a README, validates it, and can optionally create a branch, commit, and pull request.

Repository intelligence beyond README generation is strategic context, not current scope. A future
system might reuse normalized repository data for onboarding, architecture or dependency
understanding, service mapping, change-impact analysis, or incident context. The MVP should keep
reasonable extension points without implementing those workflows or their speculative
abstractions.

## Architecture today

The repository-source, safe-workspace, and local-inventory boundaries exist:

1. Frozen source models distinguish an existing local directory from a supported public Git URL.
2. Source validation currently permits local directories and unauthenticated GitHub repository
   URLs over HTTPS; it rejects credentials, other protocols, and other hosts.
3. Context-managed materialization copies a local source or shallow-clones a public remote into an
   isolated, Readify-owned temporary workspace and cleans it up after success or failure.
4. Materialization applies its own acquisition timeout and total workspace-size limit. Remote Git
   acquisition disables hooks, credentials, submodules, tags, user configuration, and interactive
   prompts.
5. The `readify inventory` CLI accepts a local directory and optional inventory limits; it is
   not yet wired to the repository-source and workspace APIs.
6. `inventory_directory` resolves and walks a supplied workspace without following symlinks.
7. The scanner excludes known sensitive files, dependency and build directories, VCS metadata,
   symlinks, junctions, and oversized files. It bounds file count, individual file size, and total
   included size.
8. It emits immutable dataclass models for included files, exclusions, and the complete inventory.
9. The CLI serializes that model as stable, path-sorted JSON to standard output or a file.
10. `classify_repository` consumes an `Inventory` and emits immutable language classifications and
    generic repository signals. Results retain counts, byte totals, matched extensions, signal
    categories, and evidence paths. Rules use only normalized text-file metadata and never access
    the workspace or file contents.

The implementation does not classify frameworks or broader tooling, run specialized analyzers,
collect an evidence bundle, call an LLM, plan or validate a README, or perform Git hosting
operations. Classification is not yet exposed through the CLI.

## Intended staged pipeline

The names below express responsibilities and boundaries, not finalized interfaces.

| Stage | Responsibility | State |
| --- | --- | --- |
| `RepositorySource` | Describe and validate an allowed local or remote repository input. | Initial typed models and policy validation exist. |
| `RepositoryWorkspace` | Materialize an isolated, bounded workspace while protecting the host from untrusted content. | Context-managed local copy and shallow public Git clone exist. |
| `InventoryScanner` | Normalize workspace contents into a deterministic, typed record of safe files and exclusions. | Initial local implementation exists. |
| `RepositoryClassifier` | Infer languages, frameworks, build systems, and tooling from inventory evidence. | Initial language and filename-backed repository-signal slice exists; frameworks and broader tooling remain planned. |
| `AnalyzerRegistry` | Select deterministic, specialized analyzers for classified repositories. | Planned. |
| `EvidenceBundle` | Hold curated facts and bounded excerpts for downstream consumers. | Planned. |
| `ReadmePlanner` | Choose an evidence-supported README structure and content plan. | Planned. |
| `ReadmeGenerator` | Use the plan and evidence to generate or update README content through an LLM. | Planned. |
| `ReadmeValidator` | Check structure, unsupported claims, safety constraints, and output quality. | Planned. |
| Git integration | Optionally create a branch, commit the validated change, and open a pull request. | Later MVP work. |

### Safety and data boundaries

Repository acquisition and workspace materialization are the host-safety boundary. They validate
allowed sources, enforce acquisition limits, isolate untrusted content, and restrict cleanup to
workspaces created by Readify. Repository content must never be executed: Readify does not run its
code, scripts, builds, package managers, hooks, or discovered commands.

Materialization limits apply to elapsed acquisition time and all bytes in the owned repository
workspace, including Git metadata and content inventory may later exclude. Inventory limits remain
a distinct policy over file count, individual file size, and normalized included content.

Inventory is the normalization and downstream-access boundary. It converts workspace contents into
bounded, typed repository facts while centralizing traversal, exclusion, and size-limit behavior.
Downstream stages must not bypass inventory to walk an unrestricted repository filesystem.

Classification operates only on normalized inventory facts. Later analyzers may perform explicitly
bounded reads when richer evidence is required, and their output should become a typed
`EvidenceBundle`. Planning, LLM generation, validation, and other downstream workflows should
consume that curated evidence rather than receive unrestricted filesystem access.

This creates a deliberate divide:

- Repository acquisition, workspace materialization, inventory, classification, analysis, evidence
  selection, and validation are deterministic and testable.
- LLM generation is probabilistic and constrained by an explicit plan and evidence bundle.

## Durable decisions

These lightweight records capture accepted direction. They do not imply that every consequence is
already implemented.

### D-001: Use Python as the primary implementation language

- **Status:** Accepted
- **Context:** The package, CLI, models, and tests are implemented in Python 3.12.
- **Rationale:** Continue the established implementation and tooling baseline.
- **Consequences:** New MVP components should normally use the existing Python package and its
  pytest, Ruff, and mypy checks.

### D-002: Keep README generation as the MVP

- **Status:** Accepted
- **Context:** Normalized repository data could support many workflows, but none has been built.
- **Rationale:** A narrow product outcome makes the pipeline testable and prevents speculative
  platform work.
- **Consequences:** Broader repository-intelligence workflows remain strategic context and do not
  drive near-term implementation.

### D-003: Analyze deterministically before using an LLM

- **Status:** Accepted
- **Context:** Trustworthy README output requires repository facts to be discovered independently
  of generation.
- **Rationale:** Deterministic stages are reproducible and can constrain probabilistic behavior.
- **Consequences:** Acquisition, workspace materialization, inventory, classification, analysis,
  evidence selection, planning, and validation remain separate from LLM generation.

### D-004: Treat repository inputs as untrusted

- **Status:** Accepted
- **Context:** An analyzed repository can contain malicious code, hooks, files, or metadata.
- **Rationale:** Inspection must not grant repository content an execution path.
- **Consequences:** Acquisition and workspace materialization protect the host. Readify does not
  execute repository code or discovered commands. Workspaces, reads, sizes, traversal, and later
  network operations must be bounded and tested.

### D-005: Make inventory the normalization and downstream-access boundary

- **Status:** Accepted
- **Context:** Arbitrary repository layouts need a stable representation before later stages can
  reason about them safely.
- **Rationale:** A portable inventory centralizes traversal, exclusion, and limit behavior while
  preventing downstream stages from using unrestricted filesystem access.
- **Consequences:** Later stages build on typed inventory output instead of independently walking
  an unrestricted repository. Changes to inventory semantics require focused safety tests.

### D-006: Give LLMs curated structured evidence

- **Status:** Accepted
- **Context:** Raw filesystem access makes scope, privacy, prompt injection, and unsupported claims
  harder to control.
- **Rationale:** Curated evidence is reviewable, bounded, and attributable to deterministic analysis.
- **Consequences:** The generator consumes an evidence bundle and plan, not the repository tree
  directly.

### D-007: Evolve through a staged, minimally extensible pipeline

- **Status:** Accepted
- **Context:** The MVP has several distinct responsibilities and a possible longer-term platform
  direction.
- **Rationale:** Clear stages support isolated testing and replacement while a milestone-driven
  approach avoids premature abstractions.
- **Consequences:** Preserve separation of concerns, but add interfaces and registries only when the
  active milestone has a concrete need for them.

### D-008: Use Readify consistently across product and technical identifiers

- **Status:** Accepted
- **Context:** Earlier repository text and technical identifiers used a legacy descriptive name.
- **Rationale:** One name avoids ambiguity in documentation, imports, commands, packaging, and
  project communication. The project is at version 0.1.0, so correcting the identity early is less
  costly than maintaining compatibility aliases.
- **Consequences:** The distribution, Python import package, module entry point, and CLI command all
  use `readify`. No legacy package or command aliases are maintained.
