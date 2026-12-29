# Hardening plan

## H0 — Baseline inventory (with empirical Phase 0)

- [x] Inspect current main, ownership and existing receipts; identify actual gaps without repeating unchanged audits. Baseline/receiving refs and retained owners are recorded in index.md.
- [x] Inventory documentation links, package contents, GitHub metadata and workflow boundaries. Scope and untested link/rendering behavior are explicit in index.md.
- [x] Record findings, severity, allowed files, owner and focused acceptance commands. See the H0 findings table; inventory does not imply H1/H2 completion.

## H1 — Incremental hardening (with each analytical package)

The checks below close the bounded H1.1 source/document package only. Repeat affected
hardening when a future analytical package changes semantics or execution inputs.

- [x] Correct stale docs/examples and reconcile setup/runtime declarations for H1.1. Current 3.15.2 source and blocked latest-lock promotion are distinct; maintained navigation labels withheld targets, while original capture README/index editions retain their pinned bytes and use separate current navigation. See progress.md.
- [x] Qualify meaningful contract/property/regression checks, structured error/logging and corrupt-input/resume behavior for the current analytical package. Reuse unchanged Phase 6 atomic/packet/offline/scheduler controls; 85 affected H1.1 checks pass. No mirrored tests added for prose edits.
- [x] Check locks, dependency licence metadata, secrets exposure, CI permissions/action pins and artifact provenance for H1.1. Inventory and exact scan scope are in progress.md; no legal/hosted certification inferred.
- [x] Measure bounded runtime/RSS and diagnose regressions without automatically increasing budgets. Current affected tests: 5.39 s, 124.8 MiB; unchanged analytical performance receipts retained.
- [x] Verify each scoped H1.1 change and retain evidence; preserve unchanged checks. Local software/document scope only; release and empirical gates below remain open.

## H2 — Release and repository tidy-up (after empirical milestone acceptance)

- [x] Implement and locally qualify the shared privacy repair through exact historical review and algorithm-qualified native capsule pins. The current reader verifies the earlier signed v1 generation, all eight native closures pass, and the full Nox suite passes 1,572 tests with 18 capability skips. Guarded publication requires the hosted consumer check and receiving-main check, with terminal evidence recorded in the repair PR and `outputs/shared-privacy-fix-20261114`. Current owner, source merge and paths are recorded in `docs/WORKSTREAM_SYNC.md`.

- [ ] Verify clean package/install, maintained entry points, full integration/reproduction and security gates.
- [x] Prepare README, citation, licence/notices, capability and Conductor reconciliation. H1.1 local consistency checks pass; release acceptance remains separate.
- [x] Prepare owner-scoped GitHub metadata fixes and stale-item disposition inventory; no blind deletion/closure. Current metadata require no changes; four PR/branch and three issue dispositions are recorded in progress.md without mutations.
- [ ] Verify source/data publication boundary, restore/recovery and exact receiving ref/files after guarded integration.
- [ ] Record terminal evidence handoff with unresolved findings and empirical limitations.
- [x] Scope `scripts/run_bounded.py` macOS process-group RSS sampling (`ps -g <pgid> -o pgid=,rss=`) in alignment with `repository-standards` so uninterruptible third-party processes cannot stall system-wide `ps -axo` scans during test or `pre-push` execution.
- [ ] Separate the Runner Closure Merkle Root from the Candidate Evidence Registry Merkle Root in `hosted_lineage.py` / `lineage_preflight.py` (with `archive-govt-nz`) so staging candidate evidence packs does not invalidate unchanged runner closures.
- [x] Expand deterministic Hypothesis metamorphic property checks across `dynamic.py`, `health.py`, `partial_identification.py` and `information.py` (time-subdivision convergence, constraint monotonicity and Blackwell garbling monotonicity).

### Public CI maintenance, 26 December 2026

- [~] Bind the read-only conflict observer to completion of Engineering
  qualification. As of 28 December, also keep direct detection on same-repository
  PRs authored and triggered by the repository owner, including reruns.
  Verify both routes on the receiving branch. Keep the CodeQL dependency
  on the downstream jobs and check the exact Scorecard and runtime pins.
  The current workflow linter
  understands the cache setting on a reusable call.
- [~] Rebuilt all seven lock and receipt pairs from the current inputs at
  751abeb. The receipts in #234 predate the updated constraints. Two clean
  checkouts produced identical bytes with uv 0.13.15. Each profile verified
  with the same package names as #234. Version changes include Polars 2.2.0
  and msgspec 0.23.0. The interchange extra now uses the same Polars pin as
  the reference environment. Two fresh resolutions with that metadata
  retained all seven lockfiles byte for byte and updated the six receipts
  bound to pyproject.toml. The package and hash lines agree with #235 at
  864f9f4. Keep macOS wheel acceptance separate.
- [~] Restore CPython 3.15.2 in the version file and the two setup-python
  inputs that selected 3.15.3. Route version-file updates through existing
  dashboard review. A hash-checked install passed dependency checks.
  The expanded engineering and workstream suite passed 309 tests with four
  skips. The longitudinal workflow again matches the signed baseline, but
  14 other workflow hashes still differ. This is not a renewal.
- [!] Nox stopped before the workload because accepted native lineage inputs
  are unavailable here. The attested route also rejects this host's verifier
  on both d5e8be5 and the candidate. Require the accepted lineage, complete
  suite, macOS and M3 evidence before integration. Leave signed artifacts,
  scientific inputs and acceptance criteria intact.
- [~] Public branch 8fe8683 received the observer and lock input repair.
  Its manual observer run 51957306661 was cancelled before a job started.
  Reconciled 6a0a41f with #235 at 7080af9. All seven sets of dependency
  rows and hashes agree with #235. Keep its analytics pair. The six other
  profiles bind the amended manifest and reproduce with the workflow's
  uv 0.13.15 and a portable invocation. All seven receipts verified.
  The 36 installed packages passed dependency checks. The bounded suite
  passed 309 tests with four skips. The four changed workflows passed
  actionlint. Signed qualification and platform evidence remain open.
- [~] Reconciled #236 and #237 after the observer passed on 31185ad.
  PyArrow 27 conflicted with published voiage 3.1.0 in the voiage,
  ecosystem and advisory resolutions. Keep 26.0.1 for those shared inputs
  until a compatible release is qualified. Allow standalone analytics to
  use 27.0.0 and retain ty 1.5.0. Two independent regenerations agreed on
  all seven locks and receipts. Renovate applied the limit only to the
  six shared files across major, minor and patch updates. Confirm the
  new checkout against the accepted lineage and native platform gates.
- [~] Reconcile the observer branch with #238 and #239. Keep Python 3.15.2,
  PyArrow 26.0.1 across the updated profiles, ty 1.5.0 and scipy-stubs
  1.18.1.3. Align interchange with the longitudinal Polars 2.2.0 pin.
  Stale clustering and audit inputs required new locks. Two uv 0.13.15
  resolutions reproduced all seven lock files and receipts. Check the
  committed snapshot and native qualification separately before reception.
- [~] Receive #240 and #242 on the same candidate. Preserve the new
  types-jsonschema and Hypothesis pins. All seven regenerated resolutions
  match every package and hash on #242. Only the portable command header
  and the receipts change. Two independent uv runs agreed byte for byte.
- [~] Reconcile #241 with the harness. Check the development version against
  the supported project range. Keep the exact Python 3.15.2 qualification
  checks for lineage, longitudinal work and Qodana. Four tests still coupled
  the pins after the 3.15.3 development update. Verify both runtimes separately.
- [~] Reconcile #244 and #243 after the observer passed on 4942bdb.
  Keep the single Renovate cap on PyArrow proposals and the published
  requirements with rpds-py 2026.12.2. Check the shared Python inputs
  against the published voiage pin and leave the standalone analytics lock
  intact. Revisit the cap when the provider supports Arrow 27.
