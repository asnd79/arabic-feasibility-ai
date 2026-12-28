# Development handoff — 2026-12-18 morning

## Governing principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Live repository review
Repository: asnd79/arabic-feasibility-ai
Main SHA verified: ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f.
Main successful historical push checks for that exact SHA:
- Tests #47947059088
- CodeQL #47946298029
- Tests #47946298150

Open PRs found by GitHub search:
- #97 tax-loss carryforward reconciliation (Draft), base integration/taxloss-maintenance-capex-20261212.
- #95 tax-loss carryforward + maintenance CAPEX integration (Draft).
- #96 pip-audit update (open, non-draft).
- #94 report hardening (Draft).
- #92 evidence provenance and decision readiness (Draft).

## PR #97: exact-SHA CI and branch-identity caveat
PR #97 description currently reports head 20e271005a97f475659754e1f15c3adfe1986c8f and links:
- Tests #50028984308 — success; all Python 3.11, 3.12, 3.13 jobs passed install, dependency audit, compileall, unit tests and core branch-coverage gate.
- CodeQL #50028984279 — success; Analyze Python code job passed.
The workflow runs are push-event runs on SHA 20e271...; there are no pull_request-event runs for that SHA.

However, GitHub compare of integration/taxloss-maintenance-capex-20261212 against feat/validate-taxloss-pr97-20261217 reports:
- status: diverged
- feat branch ahead by 14 commits and behind by 1
- merge base: 0931a94788bd0440bae3929001d8650f244182bb
- integration base ref resolves to 00f3a90390a61b2a2a69300c0d3188b2a5e7e709 in this comparison.
The PR body and branch relationship therefore need reconciliation. Do not assume the successful 20e271 push checks validate the current PR head/tree or that the PR branch is a fast-forward of the integration branch. A push-run on 20e271 is valid evidence for that SHA only.

## PR #95 and integration branch
Compare main..integration reports 49 commits ahead and 0 behind; merge base is main SHA ff57f3d...
PR #95 description cites 00f3a903... as a validated head, but a lookup for push or pull_request workflow runs on that SHA returned none in this run. Treat its exact-head CI as unverified until the current PR head SHA is retrieved and matching runs are found.

## Code review: tax-loss roll-forward
Read core/advanced_model.py and tests/test_advanced_model.py at SHA 20e271...
Implementation:
- requires 1–100 sequential annual rows;
- rejects booleans, strings, NaN/Infinity for numeric fields;
- reconstructs generated loss from negative EBIT;
- limits used losses to the opening pool and positive EBIT;
- reconciles closing pool to opening + generated - used;
- includes loss-to-profit, tampered, incomplete, non-sequential, non-finite, negative, and loss-year usage tests.
Generic tax-loss assumptions remain uncapped/no-expiry and are not Egypt/Saudi tax compliance.
No local test suite was executed in this run; the CI evidence above is remote and SHA-specific.

## Maintenance CAPEX / financing
The integration branch diff from main includes core/advanced_model.py, core/financing_model.py, core/sensitivity.py, report exports, project persistence, and tests. PR #95 claims CAPEX is separately reflected in unlevered project cash flow and operating CFADS/DSCR, and that legacy project profiles default missing maintenance fields to zero. This run did not execute an independent full integration test or hosted PDF/Excel QA.

## Data provenance and customer value
No live economic dataset/API ingestion or commercial reuse-license verification was performed. Keep source freshness, license, update frequency, and geographic coverage as unknown unless documented and verified. Do not present example profiles as market facts.
Highest customer-value gate remains end-to-end report integrity: reproducible financial figures, traceable assumptions, Arabic/English PDF layout, and independent Excel download if PDF generation fails.

## Changes this run
- Added this handoff document only; no application source code changed.
- No PR merged; main unchanged; no deployment.
- No external communications, customer data, payments, or commitments.

## Next-run priorities
1. Retrieve the actual current head SHA and base SHA for PR #97 from the pull-request endpoint; reconcile with the diverged validation branch and 20e271 exact-SHA checks.
2. Retrieve the actual current head SHA for PR #95; verify Tests and CodeQL on that exact SHA.
3. Review PR #95 and #97 full diffs together and establish the dependency/merge order; do not merge either independently until relationship is clear.
4. Run tax-loss tests on the final intended PR head; consider a regression for tiny over-use within tolerance and confirm the reconciliation tolerance cannot accept an economically negative pool.
5. Inspect the full CAPEX path across project FCF, equity flows, CFADS, DSCR, sensitivity, PDF, Excel and saved legacy profiles.
6. Trace Streamlit download controls; verify Excel remains independently available when Arabic PDF prerequisites are missing.
7. Perform hosted Arabic and English PDF visual QA with fictional data only, recording deployed commit and evidence.
8. Keep all PRs unmerged until exact-head CI, full-diff review and hosted report QA are complete.
