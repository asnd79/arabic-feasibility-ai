# Development handoff — 2026-12-21 morning

## Governing principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Live repository snapshot
- Repository: asnd79/arabic-feasibility-ai (public; connected account has admin/push permissions).
- Default branch `main`: `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`.
- Integration branch `integration/taxloss-maintenance-capex-20261212`: `1d3d386342b26345708f37e68b3fc070f43cf819`, 50 commits ahead of main, 0 behind.
- Open PRs: #92 (Draft, head `b86b24e862734a5d3c4fb9697aa07266eebe8a92`), #94 (Draft, head `ed85ed141ed4e4988b712d9c458e2cf8e15f3039`), #95 (Draft, head `1d3d386342b26345708f37e68b3fc070f43cf819`), #96 (open, head `b235a8356ba3e8b9f294526b5af8faa69d42cbbd`), #97 (Draft, head `0c053785b20c3d6375daa9526febdd36b4bee0e7`), and #98 (Draft, created this run).
- PR #95 exact-head push CI: Tests #50237319702 and CodeQL #50237319724 succeeded.
- PR #97 exact-head push CI: Tests #50360432774 and CodeQL #50360432918 succeeded. No pull_request-event runs were returned for this head.
- PR #96 exact-head pull_request-event runs: Tests #49067138797 and CodeQL #49067138785 succeeded.
- Main push CI at its current SHA has successful historical Tests #47947059088 and CodeQL #47946298029 (also Tests #47946298150).

## Key finding
PR #97 targets the integration branch, but both main-branch workflow files on main only trigger pull_request events when the base is main. Therefore the stacked PR #97 does not receive PR-event checks from those workflows. The Tests workflow also compiled `app.py core tests` but omitted the modular `app_ui/` package.

Fresh compare of integration branch against PR #97 head:
- Status: diverged.
- PR #97 head is 17 commits ahead and 2 behind integration.
- Merge base: `0931a94788bd0440bae3929001d8650f244182bb`.
- Changed files include `.github/workflows/codeql.yml`, `app_ui/advanced_model_tab.py`, `core/advanced_model.py`, `tests/test_advanced_model.py`, and tax-loss documentation. This is a code divergence, not documentation-only.

## Changes made this run
Created Draft PR #98: https://github.com/asnd79/arabic-feasibility-ai/pull/98
Branch: `fix/ci-stacked-integration-pr-validation`
- Updated Tests workflow to trigger pull_request events for `main` and `integration/**`.
- Updated CodeQL workflow with the same base-branch coverage.
- Expanded compileall to include `app_ui`.
- No application financial formulas or runtime UI behavior changed.
- PR #98 head at creation: `bd5c20135feb49295e5c3bf45850d4083d1a9f47`.
- GitHub PR mergeability initially reported false at creation, then true on subsequent lookup; no merge performed.
- No workflow runs or combined statuses were returned yet for PR #98 head when checked twice. CI is therefore pending/unverified, not passed.

## Next session — exact actions
1. Re-fetch PR #98 head and its Tests/CodeQL pull_request runs; inspect any failed job logs and repair.
2. Once #98 passes exact-head CI, consider merging only after confirming head SHA has not moved; then verify new main CI.
3. Re-fetch PR #97 metadata after #98 is merged, confirm PR-event checks now run against its current head/base, and re-check the full branch comparison.
4. Do not merge PR #95/#97 until their combined code diff and dependency order are reviewed. Preserve both histories; no force push.
5. Review tax-loss roll-forward and maintenance CAPEX across project FCF, sensitivity, CFADS, DSCR, project save/restore, PDF and Excel.
6. Perform hosted Arabic and English PDF/Excel QA with fictional data only; record deployed SHA and evidence.
7. Keep all market-data provenance and commercial reuse licensing unknown until each source's terms are actually verified.

## Safety / claims
- No PR was merged; main and production deployment were not changed.
- No local test suite or hosted visual QA was run in this session.
- No real customer data, external communications, payments, or contractual commitments were used.
