# Development handoff — 2026-12-15 afternoon

## Governing principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Live repository state checked before implementation
- Default branch: main, SHA `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`.
- Open PRs: #92 (draft, head `b86b24e862734a5d3c4fb9697aa07266eebe8a92`), #94 (draft, head `ed85ed141ed4e4988b712d9c458e2cf8e15f3039`), #95 (draft, head `0931a94788bd0440bae3929001d8650f244182bb`), and #96 (Dependabot, open).
- PR #93 is closed. No PR #97 or later existed at initial inventory.
- Main push CI: Tests #47947059088 and #47946298150; CodeQL #47946298029 — all completed successfully.
- Exact-head PR CI: #92 Tests #49029738079 and CodeQL #49029738065; #94 Tests #49029802950 and CodeQL #49029802970; #95 Tests #49477145211 and CodeQL #49477145212 — all completed successfully.
- These are CI results on the exact listed heads, not proof of hosted PDF rendering. PR #96 exact-head CI and dependency-audit result were not verified in this run.
- Morning handoff read: `docs/DEVELOPMENT_HANDOFF_2026-12-15_AM.md`.

## Morning blockers revisited
- Advanced-model PDF and Excel download controls are already in separate guarded blocks in `app_ui/advanced_model_tab.py`; an exception in PDF generation does not enclose or skip the Excel block. The morning handoff's concern was a missing hosted UI regression proof, not a confirmed control-flow defect.
- PR #95 contains maintenance CAPEX propagation into project FCF, sensitivity, and CFADS/DSCR, plus parser/profile compatibility tests.
- The tax-loss annual rows already expose annual usage and closing pool balances, but there was no centralized year-by-year reconciliation audit or cumulative roll-forward summary in the client report.

## Changes in this run
- Created branch `fix/tax-loss-reconciliation-audit` from the exact PR #95 head.
- Added `reconcile_tax_loss_carryforward` to `core/advanced_model.py`. It validates each annual roll-forward, rejects missing/non-finite/negative/inconsistent values and over-utilization, and returns total generated, total used, and closing balance.
- Added normal and tampered/incomplete schedule regression tests in `tests/test_advanced_model.py`.
- Added the three reconciliation totals to the bilingual advanced-model PDF/Excel report summary in `app_ui/advanced_model_tab.py`. Existing annual rows continue to provide the year-by-year audit trail.
- Added `docs/TAX_LOSS_RECONCILIATION.md`, including the formula and explicit jurisdiction disclaimer.
- Latest branch / PR #97 head: `1550649d331203e6eac15547971ffe064bcf8de3`.
- No local test execution was available through this GitHub-only workflow. No test success is claimed for the new head: no Actions run was returned for PR #97 head `1550649d331203e6eac15547971ffe064bcf8de3` at handoff. PR #97 is draft and targets the PR #95 integration branch, not main.

## Outstanding release gates
1. Obtain exact-head Tests and CodeQL for PR #97 (`1550649d331203e6eac15547971ffe064bcf8de3`).
2. Full review of the reconciliation helper and resulting bilingual PDF/Excel output.
3. Hosted Arabic and English PDF visual QA; record deployment, browser/PDF reader, date, and observed outcome. Do not claim success before inspection.
4. Verify PR #96's exact-head checks and dependency audit before accepting it.
5. Keep PRs #92/#94/#95 and this audit change unmerged until all relevant exact-head checks and hosted report QA are complete.

## Safety
No merge, deployment, external communication, payment, or real customer-data processing was performed. Main remains unchanged.
