# Development handoff — 2026-12-11 evening

## Governing principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Live repository state revalidated
- Repository: `asnd79/arabic-feasibility-ai`; default branch: `main`.
- `main`: `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f` (unchanged).
- PR [#92](https://github.com/asnd79/arabic-feasibility-ai/pull/92): open, draft, unmerged; base `main`; head at start of this run: `bbf7fe58ab9c65ed52dd7ec89b1deec9f04b38df`.
- Fresh compare at start of run: 64 commits ahead, 0 behind; 41 changed files.
- Repository-scoped open PR list returned only PR #92.
- PR #92 includes evidence provenance, source registry/catalog, decision readiness, risk/scenario analysis, project persistence, financing transparency, reporting changes, and expanded tests. Full-diff review remains a release gate; change volume is not itself evidence of correctness.

## Verified CI for exact starting head
GitHub Actions records queried by repository:
- Tests [run #48763211832](https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48763211832): completed, success, head `bbf7fe58ab9c65ed52dd7ec89b1deec9f04b38df`.
- CodeQL [run #48763212050](https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48763212050): completed, success, same exact head.
- Additional duplicate workflow runs #48763197621 (Tests) and #48763197612 (CodeQL) also completed successfully on the same SHA.
- These are GitHub-hosted workflow results, not a claim that tests were run locally in this session.

## Work performed in this run
- Revalidated repository metadata, default branch, open PR inventory, PR #92 head/base, recent main commits, and current compare.
- Confirmed the current PR head is 64 commits ahead and 0 behind main; no merge was performed.
- Confirmed both required CI workflows have successful results on the exact current PR head `bbf7fe58...`; this closes the earlier morning uncertainty about the handoff/code head's CI.
- Re-read `docs/ARABIC_PDF_HOSTED_QA.md` and confirmed it requires an actual PDF from the deployed app, opened in a real reader, with checks for Arabic shaping, RTL/bidi, mixed scripts, digits, embedded DejaVu Sans, wrapping, clipping, pagination, and English layout.
- Attempted to access the connected browser tabs, but this automation execution has no originating browser context. No hosted PDF was generated, downloaded, or visually inspected. The visual QA gate therefore remains NOT COMPLETED.
- No speculative code change was made: without the hosted artifact and visual evidence, a PDF-layout patch would be guesswork.

## Data integrity and release safeguards
- The source registry is discovery metadata only. Do not represent its entries as live-ingested, endpoint-tested, licensed for commercial reuse, or independently verified unless each condition is evidenced.
- Keep published facts, source estimates, user inputs, model assumptions, and AI interpretations distinct.
- Keep PR #92 draft and unmerged. Passing CI alone does not close hosted visual QA or full-diff review.
- No deployment, external communication, payment, subscription, or contractual commitment occurred.

## Next execution — ordered
1. Obtain an authorized browser session or an actual synthetic PDF artifact from the hosted Streamlit app; execute and record every checklist item, including the English control case.
2. If a visual defect is observed, implement the smallest targeted fix and a regression test; rerun Tests and CodeQL on the exact resulting PR head.
3. Perform a full security/correctness review of all 41 changed files, with special attention to financial formulas, evidence eligibility, URL handling, persistence compatibility, and report generation.
4. Refresh PR #92's description with the live head and current CI evidence only after any new code/documentation commits settle.
5. Before any merge, re-fetch and compare exact PR head/base SHAs and require all release gates. After a permitted merge, verify fresh CI on the resulting main SHA.

## Session evidence links
- PR #92: https://github.com/asnd79/arabic-feasibility-ai/pull/92
- Tests on exact head: https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48763211832
- CodeQL on exact head: https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48763212050
- Hosted PDF checklist: https://github.com/asnd79/arabic-feasibility-ai/blob/main/docs/ARABIC_PDF_HOSTED_QA.md

## 2026-12-11 continuation — Arabic PDF table direction

- Latest verified branch head: `cd67bbdbe565aa99a1851d82dcdfd0dc9e95008d`.
- Corrected Arabic PDF table reading order for cover metadata, financial summary, and detailed data tables. English table order remains unchanged.
- Added a regression test for the shared row-ordering helper in Arabic and English modes.
- GitHub Actions checks for this exact head completed successfully: unit tests on Python 3.11, 3.12, and 3.13, plus CodeQL.
- `main` remains unchanged at `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`; PR #92 remains open and draft.
- Hosted PDF visual QA remains outstanding. Do not describe Arabic PDF output as visually approved until the deployed PDF is downloaded and inspected for shaping, bidi order, mixed-script content, wrapping, pagination, and embedded font behavior. The existing `docs/ARABIC_PDF_HOSTED_QA.md` checklist is the acceptance procedure.


## 2026-12-12 evening continuation

### Live state
- PR #92 remains open, draft, unmerged; head `eff631ef2b7493b62f1a0967267c4440d46e7049`, base/main `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`; compare: 89 ahead, 0 behind, 43 changed files.
- PR #94 is also open and draft (do not overlook it); head after test repair: `3812bbdb559877c94a2b4c6c1e86483961571e5d`, base/main unchanged; compare: 12 ahead, 0 behind, 31 changed files.

### Work completed
- Found a persistence defect in PR #92: the advanced financing UI collected `adv_maintenance_capex` and passed it to CFADS/DSCR, but the project-profile allowlist and schema did not store it. Export/restore would silently reset this material financing assumption to zero.
- Fixed by adding a validated non-negative finite numeric field with default 0 to `core/project_io.py`, adding it to the app export allowlist, adding project-schema documentation, and adding round-trip, omitted-field backward-compatibility, and invalid-value tests. No schema version bump was needed because the field is optional and defaults safely for existing v1/v2 files.
- Changes are on PR #92 branch; exact head is `eff631ef2b7493b62f1a0967267c4440d46e7049`.
- PR #92 latest Tests workflow run #49012844157 was queued at last poll; CodeQL run #49012844168 was also queued. Must poll exact-head jobs before reporting a result.
- Investigated PR #94's failed CI run #48961982124. All three Python versions failed before test execution because `tests/test_reporting.py:211` contained a malformed two-backslash line continuation. Dependency audit reported no known vulnerabilities; failure was a Python SyntaxError in the test source.
- Repaired the test by using nested context managers and removed an accidental duplicate line in a follow-up commit. Current PR #94 head is `3812bbdb559877c94a2b4c6c1e86483961571e5d`. A fresh CI run for this repaired head was not yet visible at the time of handoff; verify and trigger through an authorized GitHub Actions route if necessary. Do not treat the previous failure as resolved until new CI succeeds.

### Outstanding release gates
1. Poll PR #92 Tests and CodeQL for exact head `eff631e...`; inspect logs if either fails.
2. Verify a new PR #94 workflow run on `3812bbd...`; run the full matrix and CodeQL. If no run appears, determine why the PR event did not dispatch; do not infer success from the syntax-only fix.
3. Hosted Arabic/English PDF visual QA remains NOT COMPLETED. No hosted report was generated/downloaded/visually inspected in this run. Keep both PRs draft and unmerged.
4. Full-diff correctness/security review remains outstanding, especially financial formulas, tax-loss carryforward, persistence migrations, and report output.
5. Do not merge either PR while CI or hosted PDF visual QA is pending. Main is unchanged.

### Evidence links
- PR #92: https://github.com/asnd79/arabic-feasibility-ai/pull/92
- PR #92 Tests run #49012844157: https://github.com/asnd79/arabic-feasibility-ai/actions/runs/49012844157
- PR #92 CodeQL run #49012844168: https://github.com/asnd79/arabic-feasibility-ai/actions/runs/49012844168
- PR #94: https://github.com/asnd79/arabic-feasibility-ai/pull/94
- PR #94 prior failed Tests run #48961982124: https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48961982124
- PDF QA checklist: https://github.com/asnd79/arabic-feasibility-ai/blob/main/docs/ARABIC_PDF_HOSTED_QA.md
