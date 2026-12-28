# Evening engineering handoff — 2026-12-14

## Governing principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Live state before this work
- PR #95 targets `main`; it remains open and draft.
- `main` head observed: `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`.
- Starting PR #95 head: `137d6f4f169c05e497965bdfc41a5b1bc36b8e2e`.
- Starting head had exact-head Tests run #49263892401 and CodeQL run #49263892400 completed successfully.
- Hosted Arabic/English PDF visual QA is still not available in this execution environment.

## Defect established
The annual project model did not accept maintenance CAPEX. The UI only injected maintenance CAPEX into the separately derived CFADS values for DSCR. Consequently project cash flows used for project NPV, IRR, simple payback, and equity cash flows omitted the same capital expenditure. This could overstate project returns when maintenance spending is material.

A second contract mismatch existed: project schema documentation allowed comma, semicolon, and newline separators, but the parser only accepted commas.

## Changes made on the PR #95 branch
- `core/advanced_model.py`: added optional `maintenance_capex_schedule`; validates type, length, finite values, and non-negative amounts; records annual maintenance CAPEX; deducts it from annual project free cash flow. Omitted schedules default to zero, preserving legacy callers.
- `core/sensitivity.py`: applies the same schedule in every NPV sensitivity scenario and the base case.
- `core/financing_model.py`: parser accepts comma, semicolon, or newline separators and rejects empty entries.
- `app_ui/advanced_model_tab.py`: parses the schedule once and passes it to the annual model and sensitivity matrix; CFADS is derived from the same annual rows, avoiding a second/duplicate UI-only schedule path; help text now explains the separate measures.
- Tests added for annual CAPEX cash-flow deduction, legacy zero-default behavior, invalid schedules, NPV sensitivity consistency, CFADS consistency, and schedule separators.
- `docs/FINANCIAL_MODEL_ASSUMPTIONS.md`, `docs/PROJECT_SCHEMA.md`, and `CHANGELOG.md` updated to state the corrected model contract.

## Validation status
- Exact PR #95 head at validation: `90b6855a1877ede807d65752822c8c8490d7f481`.
- Tests run #49362363461 (run 1112): completed successfully across Python 3.11, 3.12, and 3.13. Dependency audit, compile step, unit tests, and core branch-coverage reporting completed successfully in all three matrix jobs.
- CodeQL run #49362363480 (run 669): completed successfully.
- Earlier intermediate revisions had failed Tests runs while the test fixture and parser were being corrected; the exact validation head above passed.
- CI is GitHub Actions evidence; no separate local test execution is claimed.
- PDF visual QA remains outstanding, including Arabic shaping, RTL order, mixed Arabic/Latin labels, font embedding, clipping, and page breaks.
- GitHub's live `branches/main` response reports `protected: false`. The detailed branch-protection endpoint returned HTTP 403, so required-check configuration details were not readable; the branch-level protection flag is nevertheless explicitly false.

## PR overlap and merge sequencing
- PR #95 overlaps materially with both #92 and #94. Shared paths include the core model, project I/O, reporting, advanced UI, assumptions/schema documentation, and tests.
- Do not merge #92, #94, and #95 independently or in parallel. First perform a commit-level ancestry and diff reconciliation, then select one consolidated merge path to avoid duplicate or conflicting implementations.
- PR #96 is a separate pip-audit development-dependency update and should receive its own dependency-policy review.

## Safety and compatibility
- Existing function callers that omit maintenance CAPEX receive a zero schedule.
- Project schema version and persisted field names remain unchanged.
- No main-branch change, merge, deployment, customer-data processing, external message, payment, or commitment was made.
- PR #95 remains draft and must not be merged until exact-head checks, full diff review, and hosted PDF QA pass.

## Next actions
1. Poll Tests and CodeQL for the final handoff SHA; inspect failed job logs if either fails.
2. Correct any test or type issues and rerun CI on the resulting exact head.
3. Review the complete PR #95 diff for integration regressions and check PR #92/#94 overlap before any merge sequence.
4. Run Streamlit UI regression and hosted Arabic/English PDF visual QA with fictional data.
5. Only then consider a merge after verifying the exact PR head SHA and all required checks; verify CI again on the resulting `main` SHA.
