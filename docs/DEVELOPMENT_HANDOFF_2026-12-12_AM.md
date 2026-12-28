# Development handoff — 2026-12-12 morning

## Governing principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Live repository inventory
- Repository: `asnd79/arabic-feasibility-ai`; default branch `main`.
- Latest main commit returned by GitHub commit search: `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f` (message: clarify optional asset depreciation life contract).
- Open PR inventory: #92 and #94. Both are draft/open; neither was merged.
- PR #92: evidence provenance and decision-readiness workflow. Its prior handoff records hosted Arabic/English PDF visual QA as incomplete.
- PR #94: tax-loss carryforward and report-export hardening; branch `improve/quality-and-tax-loss-carryforward`. Its PR description explicitly says automated checks have not yet run; keep draft.
- Main SHA has successful push CI records: Tests run 47947059088 and 47946298150; CodeQL run 47946298029. These are historical runs on the immutable main SHA, not new tests from this run.
- Latest commit search did not expose the PR heads. Do not infer PR head SHAs from branch names or file blob SHAs.

## Work completed in this run
- Re-read the 2026-12-11 handoff and the hosted PDF QA checklist.
- Inspected live PR inventory and branch list; found the additional PR #94, which was not present in the previous handoff.
- Read the PR #94 versions of `app.py`, `core/financial_engine.py`, `app_ui/advanced_model_tab.py`, `core/reporting.py`, and `tests/test_financial_engine.py` / `tests/test_reporting.py`.
- No code was changed in this run. No local tests were run. No PR #94 CI result was verified.

## Concrete report-export defect candidate found in PR #94
In `core/reporting.py`:
- `_find_arabic_font()` returns None when no candidate/override font exists and documents a Helvetica fallback.
- `build_pdf_report(..., is_ar=True)` also silently returns unshaped Arabic when `arabic_reshaper` or `python-bidi` is unavailable (ImportError is swallowed).
- The report can therefore be emitted as a valid PDF while Arabic glyph shaping or glyph coverage is not valid. This is materially different from a reliable Arabic PDF and is not caught by the current general PDF validity test.
- The app catches report-generation exceptions and displays an error, so a future fail-closed implementation can surface a clear user-facing message while preserving Excel export; ensure the PDF and Excel actions are handled independently so PDF failure does not suppress Excel.
- Recommended fix: for Arabic output, explicitly require a usable embedded Arabic-capable font and both shaping dependencies; raise a specific, actionable error when unavailable. Keep English PDF generation independent. Add tests for missing font and missing shaping dependencies, and verify Excel remains downloadable when Arabic PDF generation is unavailable.
- Do not claim this as fixed until CI and hosted visual QA pass.

## Tax-loss carryforward review notes for PR #94
- UI labels the option as unlimited carryforward with no cap or expiry, and it is disabled by default.
- This is a generic scenario assumption, not a country-specific tax rule. Keep that disclosure prominent in the UI and exported report; do not present it as compliance with Egypt, Saudi Arabia, or another jurisdiction.
- Ensure annual tax-loss balances reconcile: opening loss balance + current-year tax loss used/created = closing balance; tax must never be negative solely because of carried losses.
- Confirm sensitivity analysis uses the same carryforward toggle and annual tax schedule as the base model.

## Data integrity / licensing
- The existing official-source catalogue is discovery metadata, not evidence of live ingestion, endpoint testing, update cadence, or commercial reuse permission.
- No live economic dataset ingestion or licensing verification was performed in this run. Preserve unknown licensing status as unknown.

## Validation and release status
- Main historical CI: successful on the exact main SHA above.
- PR #92 latest-head status: not re-fetched in this run; previous handoff reported hosted visual QA incomplete.
- PR #94: PR description says CI pending/not run; do not merge.
- Hosted Streamlit browser/PDF inspection was not available in this run. No PDF was generated, downloaded, opened, or visually inspected.
- No merge, deployment, external communication, payment, or real customer-data processing occurred.

## Next-run priority
1. Obtain PR #94 exact head SHA and inspect CI on that exact SHA; read failed job logs rather than relying on PR text.
2. Reproduce and fix the Arabic PDF silent-fallback issue with isolated tests; separate PDF failure from Excel export.
3. Check tax-loss carryforward reconciliation and report disclosure using independent expected-value cases.
4. Re-fetch PR #92 head and CI, then continue hosted PDF QA only with an authorized browser context or actual synthetic PDF artifact.
5. Keep both PRs draft/unmerged until their own latest-head checks and the hosted visual gate are complete. Avoid overlapping/duplicative merges; reconcile PR #94 against PR #92 before release.
