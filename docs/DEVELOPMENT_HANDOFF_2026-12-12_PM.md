# Development handoff — 2026-12-12 midday

## Governing principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Live state checked before changes
- Repository: `asnd79/arabic-feasibility-ai`; default branch `main`.
- Main base SHA: `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`.
- Open draft PRs: #92 and #94; neither merged.
- PR #92 head: `a0a2b387dccc01d8cc1499375ebf112916f01931`; its exact-head Tests and CodeQL pull-request runs completed successfully (run IDs 48869764927 and 48869765059).
- PR #94 head before this run: `1c77e9ce3a3ff5546536fc148cf4409192da4fad`; its exact-head Tests and CodeQL runs 48942315157 and 48942315155 completed successfully. This corrects the older PR description/handoff that still said checks had not run.
- PR #94 was the active implementation branch: `improve/quality-and-tax-loss-carryforward`.

## Defects confirmed and changes made
1. Arabic PDF silent degradation:
   - Previously, missing `arabic-reshaper` / `python-bidi` silently returned unshaped Arabic.
   - Missing or unreadable Arabic font silently fell back to Helvetica.
   - Changed `core/reporting.py`: Arabic export now raises an actionable RuntimeError unless shaping dependencies and a loadable Arabic-capable TrueType font exist. English PDF remains independent.
   - Added tests for missing font, missing shaping dependency, and English export independence in `tests/test_reporting.py`.
2. Export isolation:
   - Previously PDF and Excel generation shared one try block; a PDF failure prevented Excel generation.
   - Changed `app_ui/advanced_model_tab.py` so each download is generated and reported independently.
3. Tax-loss disclosure:
   - Replaced the stale warning that claimed losses were never carried forward.
   - UI and exported assumptions now disclose that enabled carryforward is a generic uncapped/no-expiry scenario assumption, not Egyptian, Saudi, or other jurisdiction-specific tax law.
4. Updated `docs/STREAMLIT_DEPLOYMENT.md` with the fail-closed behavior and independent export expectations.

## Commits in this run
- `4b0af87c809745aff2dfbba0b5c04dedb25f79d2` — fail closed on incomplete Arabic PDF rendering.
- `737d9f794243c118f5e85b8ac946f9e0f68fd095` — regression tests for PDF prerequisites.
- `d28afe3cb8f9d38bf2239425b7a18ffa75bfb121` — isolate PDF/Excel downloads and disclose tax-loss assumptions.
- `41f7d6be4aaffff504e982096116261afc963258` — deployment documentation.

## Validation status at handoff
- Exact-head CI for the pre-change PR #94 head passed; it does not validate the new changes.
- Fresh PR checks were queued on SHA `41f7d6be4aaffff504e982096116261afc963258`: CodeQL run 48961954985 and Tests run 48961955000. Their completion has not yet been observed.
- No local test run was possible in this connector-only execution.
- Hosted PDF visual QA is still outstanding. No deployed PDF was downloaded or visually inspected.
- PR #94 must remain draft and unmerged until checks for the final head pass and hosted Arabic/English visual QA is recorded.
- PR #92 remains draft; do not merge overlapping work without reconciling its changes with #94.
- Main was not changed. No deployment, external communication, payment, or customer-data processing occurred.

## Next action
Re-fetch PR #94 head SHA and exact-head workflow results after the current runs complete. Inspect failures and logs if any. Then complete authorized hosted PDF visual QA with fictional data, including embedded-font inspection and English regression. Reconcile #92/#94 before any merge.
