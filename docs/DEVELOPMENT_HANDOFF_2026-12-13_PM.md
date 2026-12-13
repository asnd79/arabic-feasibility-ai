# Development handoff — 2026-12-13 evening continuation

## Governing principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Live repository state (rechecked 2026-12-13)
- Repository: `asnd79/arabic-feasibility-ai`; default branch: `main`.
- Main head: `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f` (unchanged during this session).
- Main branch protection: disabled; required status checks are not configured. This is a governance risk. No settings were changed.
- Open PRs:
  - #96 Dependabot pip-audit update; head `b235a8356ba3e8b9f294526b5af8faa69d42cbbd`; non-draft.
  - #95 maintenance CAPEX / tax-loss integration; head `dec96d3295f028786c1e2e8d68ba09ab6112d35d`; draft.
  - #94 tax-loss/report hardening; head `ed85ed141ed4e4988b712d9c458e2cf8e15f3039`; draft.
  - #92 evidence provenance; head `b86b24e862734a5d3c4fb9697aa07266eebe8a92`; draft.
- PR #95 head is exactly 21 commits ahead and 0 behind main according to the earlier comparison recorded in this handoff. Its diff touches 41 files, including a broad app modularization; full regression review remains necessary.

## Verified CI at exact heads
- PR #95 `dec96d3295f028786c1e2e8d68ba09ab6112d35d`:
  - Tests run 49096195027: completed, success.
  - CodeQL run 49096195033: completed, success.
- The previous handoff incorrectly said these checks were pending. This entry supersedes that stale status.
- PR #94 `ed85ed141ed4e4988b712d9c458e2cf8e15f3039`:
  - Tests run 49029802950: completed, success.
  - CodeQL run 49029802970: completed, success.
- PR #92 `b86b24e862734a5d3c4fb9697aa07266eebe8a92`:
  - Tests run 49029738079: completed, success.
  - CodeQL run 49029738065: completed, success.
- These results apply only to the exact SHAs listed. They are not proof of hosted PDF rendering or production behavior.
- Main has no required status checks configured. The latest main head observed is from 2026-12-07; the latest Actions listing did not show a Tests/CodeQL run for that exact main SHA.

## Work completed in the 2026-12-13 midday session
- Reviewed the morning handoff, README, open PR inventory, branch comparison, financing implementation, advanced-model UI, project-profile tests, and financial-model assumptions.
- Found that `adv_maintenance_capex` and `adv_maintenance_schedule` are accepted, bounded, backward-compatible project fields and have round-trip/legacy-default tests, but were missing from the published project schema field table.
- Added both fields to `docs/PROJECT_SCHEMA.md`, including defaults, bounds, schedule input shape, and the CFADS/DSCR-only role.
- Commit: `c14a292ab53eaf5f73ed0e244dd5ec9fd1799137`.

## Technical review observations
- The advanced UI parses the year-specific maintenance schedule, falling back to the fixed annual amount when blank.
- The UI derives explicit operating CFADS from NOPAT + depreciation − change in working capital − maintenance CAPEX, then supplies it separately to the financing model. The project cash-flow series is passed unchanged, preventing a second maintenance deduction from project FCF.
- The financing helper rejects invalid/negative/non-finite maintenance values and excludes salvage proceeds and final working-capital release from its CFADS derivation.
- Project-profile tests cover older files defaulting the new fields and round-tripping both maintenance inputs.
- PR #95 has a broad UI extraction (`app.py` reduction and multiple new `app_ui` modules). Passing CI is encouraging but not a substitute for a focused manual/full-diff regression review of each tab, session-state restoration, report exports, and user-visible behavior.

## Remaining blockers and governance
- No local test runner or hosted Streamlit browser was available in this execution; no local tests or visual QA are claimed.
- Hosted Arabic/English PDF visual QA remains outstanding: generate files with fictional inputs and inspect Arabic shaping, RTL tables, embedded fonts, clipping, page breaks, and English independence.
- Main branch protection is disabled. Before considering a merge, configure protection/rules requiring the appropriate CI checks and prevent unreviewed direct pushes. This session did not change repository settings.
- Reconcile overlapping changes in #92, #94, and #95 before selecting a single merge path; avoid merging duplicate or conflicting implementations.
- No market datasets were ingested. Publisher, source URL, scope, units, dates, update cadence, licence, commercial terms, and confidence remain unverified; keep them unknown until checked.

## Next actions
1. Complete full-diff regression review of PR #95 modular UI extraction and report/export paths despite green exact-head CI.
2. Add or run targeted tests for maintenance schedule parsing, CFADS/DSCR propagation, no double deduction from project FCF, and old-profile defaults; then confirm the full supported Python matrix and coverage gate.
3. Inspect PR #96 dependency update and its exact-head CI before accepting it.
4. Reconcile #92/#94/#95 overlap and choose one coherent merge sequence.
5. Complete hosted Arabic/English PDF visual QA using fictional inputs.
6. Address main branch protection and required CI checks before any merge.
7. Before any merge, re-fetch PR head SHA, confirm exact-head tests and CodeQL, verify review state, and after merge confirm CI on the new main SHA.

No merge, deployment, external message, payment, customer-data processing, or external obligation occurred.
