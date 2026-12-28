# Development handoff — 2026-12-14 evening continuation

## Governing principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Live repository state checked
- Repository: `asnd79/arabic-feasibility-ai`; default branch: `main`.
- Main SHA: `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f` (unchanged; branch protection is disabled).
- Open PRs:
  - #96 Dependabot pip-audit update; head `b235a8356ba3e8b9f294526b5af8faa69d42cbbd`; open, non-draft.
  - #95 integration of tax-loss carryforward and maintenance CAPEX; head `34c8792db529c14499001c8efe2f8c3e8a00d633`; open, draft; base main.
  - #94 report/tax-loss hardening; head `ed85ed141ed4e4988b712d9c458e2cf8e15f3039`; open, draft.
  - #92 evidence provenance; head `b86b24e862734a5d3c4fb9697aa07266eebe8a92`; open, draft.
- PR #95 comparison before this handoff: 45 commits ahead, 0 behind, 39 files changed. Re-fetch compare before any integration/merge decision.
- Recent pushes include many successive commits to PR #95. Historical CI success on earlier heads must not be attributed to the latest SHA.

## Work performed in this continuation
- Revalidated live repository metadata, main SHA, open PR inventory, recent commits, workflow runs, PR #95 head/base and compare.
- Inspected the integration branch's annual project cash-flow implementation, financing/CFADS helper, advanced-model UI, sensitivity path, and randomized model-invariant tests.
- Found a concrete customer-facing inconsistency in the advanced-model UI: the schedule help text claimed the year-specific maintenance CAPEX schedule affected CFADS/DSCR only, but the actual annual project model deducts it from project free cash flow too. That is correct for project NPV/IRR/payback and separately for CFADS/DSCR; the explanatory UI was wrong.
- Corrected both Arabic and English help text:
  - Fixed annual maintenance CAPEX is deducted from project free cash flow (NPV/IRR/payback) and from the separate CFADS calculation (DSCR).
  - A populated annual schedule replaces the fixed annual amount.
  - The schedule is deducted once within each independent cash-flow basis.
- Commit: `34c8792db529c14499001c8efe2f8c3e8a00d633`.
- This is a UI wording correction only; no financial formula was changed.
- No local test run is claimed.

## CI status at handoff
- PR #95 head `34c8792db529c14499001c8efe2f8c3e8a00d633`: no workflow run was returned for this exact SHA when queried immediately after the push. Treat exact-head Tests and CodeQL as pending/unverified until GitHub Actions reports runs for this SHA.
- Runs #49362716628 (Tests) and #49362714654 (CodeQL) were in progress on earlier head `66d85aac6ce726a3b10afb1b3df704f48b397625`; they do not validate the new UI wording commit.
- Runs #49362605237 (Tests) and #49362605042 (CodeQL) were in progress on earlier head `6ae3648a5c064e05151e174c8dc6088c24819b11`.
- Older successful runs on `90b6855a...` and earlier SHAs are historical only.
- PRs #92 and #94 had exact-head success recorded in prior handoffs, but no new merge is authorized by those results.

## Release gates / known blockers
1. Poll or dispatch Tests and CodeQL for exact PR #95 head `34c8792...`; inspect any failed logs and fix before claiming success.
2. Run integrated regression after the large UI extraction (`app.py` reduction and new `app_ui` modules): tabs, session state, crop/manufacturing inputs, persistence restore, sensitivity, finance and downloads.
3. Hosted Arabic/English PDF visual QA remains NOT COMPLETED. No deployed PDF was generated/downloaded/inspected in this run. Do not mark RTL, shaping, fonts, clipping, or pagination as passed.
4. Review PR #96's dependency change separately; green CI does not replace review of the changed dependency range and lock/audit scope.
5. Reconcile overlapping #92/#94/#95 changes and use a deliberate merge order; do not merge parallel overlapping app/report changes blindly.
6. Branch protection is disabled on main. Do not change repository settings without explicit authorization; document this release-control risk.
7. Before any merge, refresh exact PR head/base SHAs and all required checks; after any permitted merge, verify CI on the resulting main SHA.

## Evidence links
- PR #95: https://github.com/asnd79/arabic-feasibility-ai/pull/95
- Latest UI wording commit: https://github.com/asnd79/arabic-feasibility-ai/commit/34c8792db529c14499001c8efe2f8c3e8a00d633
- Earlier-head Tests #49362716628: https://github.com/asnd79/arabic-feasibility-ai/actions/runs/49362716628
- Earlier-head CodeQL #49362714654: https://github.com/asnd79/arabic-feasibility-ai/actions/runs/49362714654
- PDF QA checklist: https://github.com/asnd79/arabic-feasibility-ai/blob/main/docs/ARABIC_PDF_HOSTED_QA.md

No merge, deployment, external communication, payment, subscription, or contractual commitment occurred.
