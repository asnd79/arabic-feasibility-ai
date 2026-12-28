# Development handoff — 2026-12-17 morning

## Governing principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Live review (2026-12-17)
Repository: asnd79/arabic-feasibility-ai
Main SHA observed: ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f.
Open PRs from GitHub search:
- #97 — tax-loss carryforward reconciliation; Draft; targets integration/taxloss-maintenance-capex-20261212.
- #95 — tax-loss carryforward + maintenance CAPEX integration; Draft.
- #96 — pip-audit dependency update; open, non-draft.
- #94 — report hardening; Draft.
- #92 — evidence provenance and decision readiness; Draft.
Previous handoff docs were read, including 2026-12-15 AM and PM notes.

## Exact CI evidence and important distinction
- Main SHA ff57f3d... has successful push runs: Tests #47947059088, CodeQL #47946298029, Tests #47946298150. These are historical checks for that exact main SHA.
- PR #94 SHA 3812bbdb559877c94a2b4c6c1e86483961571e5d has successful Tests #49012890561 and CodeQL #49012890575.
- PR #97 description reports head 20e271005a97f475659754e1f15c3adfe1986c8f, but querying workflow runs for that SHA returned no runs.
- The prior PM handoff identifies a temporary validation branch commit 692321f1038220c4345d288b5db877b7c448d57b. Both workflows passed on that validation commit: Tests #49565277611 (Python 3.11/3.12/3.13, dependency audit, compileall, unit tests, core branch coverage) and CodeQL #49565277564. This validates the temporary validation commit only, NOT the current PR #97 head.
- The validation commit changes CodeQL push filters to include feat/**. The tested SHA is not demonstrated to be the current PR #97 head; do not claim exact-head validation or fast-forward equivalence without checking tree and branch refs.
- Tests workflow on integration branch currently has push branches main and feat/**, but pull_request only targets main. CodeQL file read from integration branch showed push only main; the validated temporary commit changes it to main + feat/**.
- PR #97's own body states it is stacked on integration branch. Its reported head and the temporary validation commit must be reconciled before relying on CI.

## Code review performed
Read at SHA 20e271...:
- core/advanced_model.py
- tests/test_advanced_model.py
- docs/FINANCIAL_MODEL_ASSUMPTIONS.md

Tax-loss reconciliation implementation:
- Requires ordered sequential annual rows (1–100).
- Requires finite EBIT, tax_loss_used, and closing tax_loss_balance.
- Rejects negative used/closing balances.
- Reconstructs generated losses from negative EBIT and opening pool.
- Prevents use beyond opening pool and positive EBIT.
- Checks closing balance against opening + generated − used using isclose tolerance.
- Reports total generated, used, and closing pool.
- This is a code review, not a fresh local test execution. Existing tests include loss-to-profit roll-forward and tampered/incomplete schedule cases.

Financial assumptions document explicitly says tax-loss carryforward is generic, uncapped, no-expiry, no-refund, and not jurisdiction-specific. Do not market it as Egypt/Saudi tax compliance.

Maintenance CAPEX notes in prior handoff/PR #95 describe separate deductions in unlevered project FCF and independently derived operating CFADS. This run did not independently inspect every downstream UI/report integration or execute the full test suite locally.

## Data provenance
README identifies the project as an early-stage educational/analytical tool, not a complete professional feasibility-study system. Example profiles are explicitly illustrative. No live dataset ingestion, API validation, publication/retrieval timestamps, update schedule, or commercial reuse-license review was performed in this run. Preserve unknown status rather than claiming data integration.

## Changes in this run
- No source code changed.
- No PR merged; no deployment; main unchanged.
- No customer data, external communications, payments, or commitments.
- This handoff records the exact evidence and unresolved CI routing/branch identity issue.

## Next-run priorities
1. Resolve the actual PR #97 head SHA from the PR endpoint and compare its tree with the tested validation commit 692321f...; do not infer equality from commit messages.
2. If the PR head differs, run Tests and CodeQL on the exact final head using a supported branch/workflow trigger, then re-query both runs.
3. Inspect PR #95 and #97 diffs together; confirm stacked base relationship and avoid merging either until dependency order is clear.
4. Independently test tax-loss reconciliation cases: loss year, partial offset, full offset, unused balance, tampered opening/closing, missing rows, NaN/inf, and boolean values.
5. Verify CAPEX is deducted once in each separate measure: project FCF, equity cash flow derived from project FCF, operating CFADS, DSCR, sensitivity, PDF and Excel.
6. Trace actual advanced UI download controls and verify Excel remains downloadable if Arabic PDF generation fails.
7. Complete hosted Arabic and English PDF visual QA with fictional data only; record browser, deployment version, date, and evidence.
8. Keep all PRs unmerged until exact-head CI, full-diff review, and hosted report QA are complete.
