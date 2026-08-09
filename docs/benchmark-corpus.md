# Benchmark repository corpus

Readify uses a pinned public-repository corpus to catch regressions and compare pipeline output as
the product advances. The machine-readable source of truth is
`benchmarks/repositories.toml`. Repository code is untrusted input and must never be executed.

## Profiles

| Profile | When to run | Contents | Required outcome |
| --- | --- | --- | --- |
| `routine` | After each meaningful pipeline advancement. | Six repositories that fit normal inventory limits. | Every implemented stage completes with stable, reviewable output. |
| `milestone` | Before declaring a roadmap milestone complete. | The routine profile plus the TypeScript stress case. | Routine cases pass and resource-limit cases fail safely and actionably. |

The default profile is `routine`. A milestone run is not a performance benchmark: it verifies
bounded behavior and stage-level correctness across representative repositories.

## Selected repositories

| Repository | Main languages | Pinned tree size | Role |
| --- | --- | ---: | --- |
| [pallets/itsdangerous](https://github.com/pallets/itsdangerous) | Python | 50 blobs / 276 KiB | Tiny packaged library with a `src` layout. |
| [go-chi/chi](https://github.com/go-chi/chi) | Go | 99 blobs / 395 KiB | Small library with examples and conventional Go metadata. |
| [expressjs/express](https://github.com/expressjs/express) | JavaScript | 213 blobs / 697 KiB | Established npm web framework with substantial tests. |
| [spring-projects/spring-petclinic](https://github.com/spring-projects/spring-petclinic) | Java, CSS, HTML | 131 blobs / 1.34 MiB | Mixed frontend/backend web application. |
| [BurntSushi/ripgrep](https://github.com/BurntSushi/ripgrep) | Rust, Python, Shell | 237 blobs / 3.11 MiB | Multi-crate CLI and systems project. |
| [jqlang/jq](https://github.com/jqlang/jq) | C, M4, Shell | 428 blobs / 4.54 MiB | Native build tooling, one gitlink, and a file over the default per-file limit. |
| [microsoft/TypeScript](https://github.com/microsoft/TypeScript) | TypeScript | More than 53,000 blobs / 256 MiB | Milestone-only stress case expected to hit a configured resource limit. |

Tree measurements describe Git blobs at the pinned commit, not Readify inventory results. GitHub's
tree response for TypeScript is truncated, so its values are conservative lower bounds. Exact
commits and captured GitHub metadata are recorded in the manifest.

## Execution protocol

1. Materialize each repository through Readify's acquisition and workspace boundary at the exact
   pinned commit. Do not follow the upstream default branch automatically.
2. Do not run repository scripts, hooks, builds, package managers, tests, or discovered commands.
3. Run only the Readify stages implemented by the current milestone and retain structured outputs
   outside the analyzed repository.
4. Compare deterministic stages exactly where practical. Review probabilistic README output using
   evidence attribution and validator results rather than byte-for-byte equality.
5. Treat network or upstream availability failures separately from product regressions. A missing
   upstream repository requires a deliberate corpus maintenance change, not an automatic fallback.

The current implementation cannot yet acquire these repositories. Until the active repository
source and safe-workspace milestone is complete, the manifest is the durable contract and CI
validates it offline. Do not add a standalone cloning shortcut around the safety boundary.

## Evolving expectations

Add assertions only when the relevant pipeline stage exists:

- Acquisition: pinned checkout identity, time/size limits, cleanup, and actionable failures.
- Inventory: stable included/excluded records and resource-limit behavior.
- Classification: expected languages, frameworks, build systems, and supporting evidence.
- Analysis: required evidence facts and bounded excerpts.
- Generation: evidence attribution, required sections, and validator findings.

When updating a pin or replacing a repository, record why, refresh its metadata, review output
changes, and update the operational handoff. Never update benchmark pins implicitly.
