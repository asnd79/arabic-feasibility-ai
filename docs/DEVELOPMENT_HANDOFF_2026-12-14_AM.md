# Development handoff — 2026-12-14 morning

## Governing principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Live repository review
- Repository: `asnd79/arabic-feasibility-ai`; default branch: `main`.
- Latest main commit observed: `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f` — "Clarify optional asset depreciation life contract".
- Open PRs returned by GitHub search:
  - #95 — Integrate tax-loss carryforward and maintenance CAPEX financing; draft; updated 2026-12-13 18:31 UTC.
  - #96 — Dependabot pip-audit requirement update; open, non-draft.
  - #94 — Improve quality: tax-loss carryforward and report export hardening; draft.
  - #92 — Evidence provenance and decision-readiness workflow; draft.
- The previous handoff is available on `integration/taxloss-maintenance-capex-20261212`; it was read in full.
- Current open PR inventory contains no #97 or later PR in the returned search results.

## Exact CI evidence
- PR #94 repaired code head: `3812bbdb559877c94a2b4c6c1e86483961571e5d`.
- GitHub Actions runs queried by this exact SHA:
  - Tests run #49012890561: completed, conclusion success.
  - CodeQL run #49012890575: completed, conclusion success.
- These results are specific to that SHA. They do not establish CI for PR #95, #92, #96, or any later commit.
- Main combined status query returned no status entries; do not interpret an empty status list as proof of a successful CI run.
- Exact current head SHA for #92/#95/#96 was not resolved through the available connector calls in this run.

## Technical findings from code and docs
- Read `docs/ARABIC_PDF_HOSTED_QA.md` and the current `core/reporting.py` on branch `improve/quality-and-tax-loss-carryforward`.
- Arabic PDF generation now fails closed if arabic-reshaper/python-bidi are missing, if no Arabic-capable TrueType font is found, or if font registration fails.
- English PDF generation bypasses Arabic-only dependencies.
- Excel generation is a separate function; this separation alone does not prove the Streamlit UI presents independent download actions.
- Excel text cells are guarded against formula injection, including leading tab and carriage return.
- Hosted PDF visual QA remains outstanding. No hosted file was generated or visually inspected in this run.
- Official-source catalogue remains discovery metadata; no live dataset ingestion, endpoint verification, update schedule, or commercial reuse license verification was performed.

## Changes in this run
- Added this handoff record on `integration/taxloss-maintenance-capex-20261212`.
- No application code changed.
- No PR merged, no deployment, no external communication, no payment, and no real customer data processed.

## Next-run priorities
1. Resolve exact current head SHA for #95 and #92; fetch workflow runs for each exact SHA and inspect any failed job logs.
2. Review #95 full diff against #92/#94. Verify tax-loss annual opening/usage/closing balances reconcile and maintenance CAPEX is deducted from operating CFADS/DSCR without double-deduction from project free cash flow.
3. Verify old project-profile files without maintenance CAPEX fields load with safe defaults and round-trip without losing existing fields.
4. Inspect #96 dependency diff and exact-head CI; check the lock/requirements consistency and audit result before merging.
5. Test Streamlit UI error handling so an Arabic PDF failure does not block Excel download.
6. Complete hosted Arabic and English PDF visual QA using fictional values only, and record browser/PDF-reader, date, and pass/fail evidence.
7. Keep all feature PRs draft/unmerged until exact-head CI, full-diff review, and hosted PDF QA are complete. Do not merge based on another PR's CI.
