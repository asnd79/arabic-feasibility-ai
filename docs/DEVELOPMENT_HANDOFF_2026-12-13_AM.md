# Development handoff — 2026-12-13 morning

## Governing principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Live repository inventory
- Repository: asnd79/arabic-feasibility-ai; default branch main.
- Latest main commit observed: ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f (2026-12-07; clarify optional asset depreciation life contract).
- Open PRs observed on 2026-12-13:
  - #96 Dependabot pip-audit development dependency update; open, non-draft.
  - #95 Integrate tax-loss carryforward and maintenance CAPEX financing; draft.
  - #94 Improve quality: tax-loss carryforward and report export hardening; draft.
  - #92 Evidence provenance and decision-readiness workflow; draft.
- New #95 and #96 supersede the previous 2026-12-12 inventory. Do not assume #95 and #94 are independent; #95 explicitly converges modular-model and maintenance-CAPEX work with tax-loss logic.

## Verified work and defect status
- Re-read previous handoff and hosted PDF QA checklist.
- Inspected live PR list, recent main commits, branch inventory, PR #94 reporting implementation and reporting tests.
- Important correction to prior handoff: the Arabic PDF fail-closed fix is now present on branch improve/quality-and-tax-loss-carryforward:
  - Arabic export requires arabic-reshaper and python-bidi; missing dependencies raise actionable RuntimeError.
  - Missing Arabic-capable TrueType font raises RuntimeError; failed font registration also raises.
  - English PDF does not require Arabic font/shaping dependencies.
  - Excel generation remains a separate function, so it can be called independently.
  - Tests cover missing font, missing shaping dependency, and English PDF independence.
- This is automated implementation evidence only. It does not prove hosted visual correctness or app-level download-button independence.

## Exact-head CI evidence
- PR #94 description identifies repaired code head 3812bbdb559877c94a2b4c6c1e86483961571e5d.
- GitHub Actions for that exact SHA:
  - Tests run 49012890561: completed success.
  - CodeQL run 49012890575: completed success.
  - All three unit-test matrix jobs (Python 3.11, 3.12, 3.13) completed successfully; dependency audit, compilation, unit tests and branch-coverage gate steps succeeded.
- Do not extend these results to later commits or to PR #95.
- PR #92 body refers to abbreviated head eff631e and earlier runs were pending; exact full SHA/current head and fresh CI were not established in this run.
- PR #95 exact head SHA and its CI were not established in this run.
- PR #96 CI was not inspected.
- No hosted Streamlit browser session was available; no deployed PDF was generated, downloaded, opened, or visually inspected.

## Data provenance and licensing
- Official-source catalogue remains discovery metadata. No live dataset ingestion, API endpoint verification, update scheduling, or commercial reuse licensing check was performed.
- Preserve unknown licensing and ingestion states as unknown. Do not label sources as integrated or tested.

## Changes in this run
- Added this handoff record on branch integration/taxloss-maintenance-capex-20261212.
- No application code changed, no merge, no deployment, no external communication, no payment, and no real customer data processing.

## Next-run priorities
1. Fetch exact PR #95 head and CI; inspect failures and compare its full diff with #94 and #92.
2. Confirm PR #95 tax-loss balance reconciliation and maintenance CAPEX / CFADS / DSCR treatment, including no double deduction from project FCF and backward-compatible project profiles.
3. Obtain exact current PR #92 head and CI; avoid relying on abbreviated SHA.
4. Verify app-level export actions are independent: Arabic PDF failure must not prevent Excel download.
5. Complete hosted Arabic and English PDF visual QA using fictional values only; inspect actual downloaded files at 100% zoom and record evidence.
6. Keep PRs draft/unmerged until their own exact-head CI, full-diff review, and required report QA pass. Main remains unchanged.
