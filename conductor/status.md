# Current repository status

## Research scope

The active deliverable is a public-evidence feasibility, non-identification and
decision-sufficiency study. Use existing public material and permitted archive
copies. The current milestone keeps restricted-source access, custodian requests,
new collection and external submission outside its scope.

- The [empirical track](tracks/nz_au_empirical_20261106/index.md) records the
  public appraisal and source reconciliation. The
  [first-comparison audit](tracks/nz_au_empirical_20261106/first-comparison-audit-20261109.json)
  records the missing compatible baseline, wastewater and independent outcome
  observations. The applied comparison remains open in
  [issue #3](https://github.com/edithatogo/tobac/issues/3).
- The [research gates](research-gates.md) carry identification, calibration,
  provenance, governance and permissible-use decisions. The
  [roadmap](roadmap.md) records access-dependent work and the steps to qualify
  an upstream provider for a specific application need. The
  [library reuse review](../docs/engineering/LIBRARY_REUSE_REVIEW.md#first-provider-use-case)
  records the first Voiage use case.
- Follow the [manuscript checkpoint](workflow.md#manuscript-checkpoint) and
  paper-specific records for author facts, declarations and approval. The
  [dynamic methods track](tracks/dynamic_frontier_20261108/index.md) records
  candidate methods and their remaining empirical requirements.

## Engineering and dependency maintenance

- Protected pull requests run the five required jobs. Use the
  [Engineering workflow](../.github/workflows/engineering.yml) for their
  definitions and [PR #193](https://github.com/edithatogo/tobac/pull/193) for
  the last quality-session consolidation.
- The [Community Standards audit](../.github/workflows/community-standards.yml)
  runs on `main`, for merge groups, and on demand.
- Engineering owns the hosted Voiage qualification. Its single macOS job runs
  both the locked application suite and the exact published-wheel check. The
  [Voiage guidance](../docs/engineering/VOIAGE_PYTHON315.md) records the two scopes.
- The package portability and scientific reproduction workflows skip a
  `main` push that only changes this status page. Use their manual dispatch
  routes for an explicit cross-platform qualification.
- Renovate groups `jax` and `jaxlib`. Review the ecosystem lock and actual
  native execution together before adopting the next candidate. The
  [maintenance guide](../docs/engineering/DEPENDENCY_MAINTENANCE.md) gives
  the lock, security and dependency graph requirements.

## Dependency qualification on 28 December 2026

Python 3.15.3 is the local development default. The signature verifier,
Nox sessions, dependency resolver and Qodana checks still require an
explicit Python 3.15.2 interpreter. Ruff 0.17.8 limits its encoding warning
to earlier Python targets because UTF-8 became the default in 3.15. The
encoding counterexample now uses a 3.14 lint target. All nine policy tests
passed locally on Python 3.15.3 with the repository lint target unchanged.

[Run 52192675977](https://github.com/edithatogo/tobac/actions/runs/52192675977)
resolved, installed with hashes and checked all six affected profiles on Linux
x86_64 with Python 3.15.2. The candidate combines the SciPy stubs, JSON Schema
stubs and Hypothesis updates in PRs #239, #240 and #242. The two typing
dependencies numpy-typing-compat and optype also advanced. All seven receipt
checks pass against the new inputs, including unchanged analytics.

This checks Linux dependencies only. The signed native inventory still needs
renewal by the qualified signer. There is no new scientific acceptance.

## Dependency qualification on 27 December 2026

[PR 238](https://github.com/edithatogo/tobac/pull/238) restores Python 3.15.2
and PyArrow 26.0.1. The [resolver on main](https://github.com/edithatogo/tobac/actions/runs/52190447365)
rejected PyArrow 27 because Voiage 3.1.0 requires an earlier major version.
[Candidate 750c38a](https://github.com/edithatogo/tobac/actions/runs/52190965327)
passed all four Linux resolution and hash-install jobs. The ecosystem lock
updates ty to 1.5.0. All seven local lock receipts match their inputs.

The November 22 native signature verifies, but 14 workflow files and the
runtime lock differ from the signed inventory. A new qualified native run
and signed receipt remain outstanding. The scientific scope is unchanged.

## Verification and remaining work

- Baseline `5809c50` passed [alint and RepoHealth](https://github.com/edithatogo/tobac/actions/runs/44985096496).
  Verify the signed workflow digests and the five required hosted checks for
  each publication. The Voiage job covers numerical and installed-library checks.
- The [Scorecard run](https://github.com/edithatogo/tobac/actions/runs/44981202222)
  records the dependency-pinning fixes. The remaining findings concern
  [fuzzing recognition](https://github.com/edithatogo/tobac/security/code-scanning/33),
  [repository age](https://github.com/edithatogo/tobac/security/code-scanning/38),
  [review activity](https://github.com/edithatogo/tobac/security/code-scanning/39)
  and [badge registration](https://github.com/edithatogo/tobac/security/code-scanning/40).

## History

Use the [tracks registry](tracks.md) for track dispositions and the
[archive index](archive/index.md) for completed plans. The
[status record through 22 November 2026](https://github.com/edithatogo/tobac/blob/5809c50e425e82b8caff09acb057867b8725ce6e/conductor/status.md)
retains the dated acceptance receipts, scope decisions and superseded checkpoints
in their published edition.
