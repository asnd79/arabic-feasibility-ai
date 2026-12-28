# Development handoff — 2026-12-15 morning

## Governing principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Live repository review
- Repository: `asnd79/arabic-feasibility-ai`.
- Latest main SHA observed: `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`.
- Open PR inventory from live GitHub search:
  - #95 — Integrate tax-loss carryforward and maintenance CAPEX financing; Draft; updated 2026-12-14 18:39 UTC.
  - #96 — pip-audit development dependency update; open, non-draft.
  - #94 — tax-loss carryforward and report export hardening; Draft.
  - #92 — evidence provenance and decision-readiness; Draft.
- No #97+ appeared in the returned open-PR search results.
- Previous handoff `docs/DEVELOPMENT_HANDOFF_2026-12-14_AM.md` was read in full.

## CI evidence
- Main SHA above has successful push workflow runs:
  - Tests #47947059088 — completed success.
  - CodeQL #47946298029 — completed success.
  - Tests #47946298150 — completed success.
- PR #94 exact code SHA `3812bbdb559877c94a2b4c6c1e86483961571e5d` has successful Tests #49012890561 and CodeQL #49012890575, as established in prior handoff.
- PR #95 exact current head SHA could not be resolved through available GitHub connector operations in this run; no exact-head CI claim is made for #95, #92, or #96.
- Do not treat prior PR #94 checks as validation of the later integration branch or #95.

## Code review findings
- Read `core/reporting.py`, `tests/test_reporting.py`, `docs/ARABIC_PDF_HOSTED_QA.md`, and `app.py` on the relevant feature branches.
- Arabic PDF export fails closed when shaping dependencies are absent, when no Arabic-capable TrueType font is found, or when font registration fails.
- English PDF export bypasses Arabic-only font and shaping dependencies.
- Automated tests cover missing shaping dependency, missing font, English PDF independence, PDF byte signature, Arabic PDF generation, and embedded DejaVu font when available.
- Excel export has separate `build_excel_report` implementation, sets worksheet RTL, and escapes formula-like untrusted text including tab/CR and Unicode whitespace prefixes.
- The root `app.py` delegates advanced-model rendering to UI modules. This inspection did not establish that the actual advanced-model UI exposes independent PDF and Excel download controls. Verify the delegated module and exercise the app.
- PR #95 description states maintenance CAPEX is deducted separately in project free cash flow and operating CFADS/DSCR, with matching sensitivity and report schedules, and adds backward-compatible project-profile defaults. This is a PR claim, not independently verified by exact-head test execution in this run.
- The requested tax-loss opening/usage/closing reconciliation and no-double-deduction audit remains outstanding.
- Hosted Arabic/English PDF visual QA remains outstanding. No deployed report was generated or visually inspected.

## Data provenance
- Official-source catalogue remains discovery metadata only.
- No live dataset ingestion, endpoint validation, retrieval schedule, or commercial reuse-license review was performed.
- Keep licensing, freshness, and API integration state explicitly unknown until independently verified.

## Changes in this run
- Added this handoff document on `integration/taxloss-maintenance-capex-20261212`.
- Documentation-only change; no application code changed.
- No PR merged, no deployment, no external communication, no payment, and no real customer data processed.

## Next-run priorities
1. Resolve exact current head SHA of #95 and #92; query workflow runs for those exact SHAs.
2. Inspect failed job logs if any; do not generalize CI across commits.
3. Review #95 diff against #92/#94 and verify annual tax-loss balance reconciliation.
4. Verify maintenance CAPEX treatment across project FCF, equity cash flow, CFADS, DSCR, sensitivity, and report tables; ensure no duplicate subtraction within any metric basis.
5. Trace the advanced-model UI module to confirm PDF and Excel downloads are independent when Arabic PDF raises RuntimeError.
6. Test legacy project JSON without maintenance fields and round-trip preservation.
7. Complete hosted Arabic and English PDF visual QA using fictional values only; record deployment, browser/PDF reader, date, and pass/fail evidence.
8. Inspect #96 exact diff, exact-head CI, and dependency audit before considering acceptance.
9. Keep feature PRs draft/unmerged until exact-head CI, full-diff review, and hosted report QA are complete.
