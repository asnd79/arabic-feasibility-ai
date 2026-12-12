# Development handoff — 2026-12-09 continuation

## Governing principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Live state at start
- Repository default branch: `main`.
- Active PR: [#92](https://github.com/asnd79/arabic-feasibility-ai/pull/92), open, draft, unmerged.
- Base SHA: `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`.
- Before this run, PR head was `5c4bfebfe0249cb8eda813ccb123783b07dea654`.
- PR #92 compared to main: 35 commits ahead, 0 behind at start.
- Main's latest observed commit remained `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`.
- PR #91 remains closed/unmerged; do not revive it.

## Root cause found from CI logs
- Workflow run [Tests #960](https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48245518074) failed on Python 3.11, 3.12, and 3.13.
- Each matrix job ran 302 tests and failed the same assertion in `tests/test_reporting.py::test_evidence_source_urls_are_clickable_in_pdf_and_excel`.
- The failing fixture puts a URL in the generic `Details` column of an evidence-register table. The PDF renderer only made cells clickable when the column key was literally `Source URL` or `License / terms URL`.
- This is a real customer-facing bug: the evidence register is emitted as `Record ID / Field / Details`, so the actual source URL sits in `Details` and was not clickable.
- The old test also assumed the URL must appear as uncompressed raw bytes in a PDF page stream. ReportLab compresses page content; raw-byte presence alone is not a robust PDF-link assertion.

## Changes made
1. `core/reporting.py` now creates a PDF link annotation for any table cell whose complete value passes the strict `_is_safe_http_url` validator, regardless of the column label. Unsafe values remain ordinary escaped text.
2. `tests/test_reporting.py` now asserts the generated PDF contains `/Annots`, `/URI`, and the expected URI value, and adds a regression case ensuring a `javascript:` value does not create a URI annotation.
3. No financial calculations, source statuses, persistence formats, or main-branch files were changed.

## Commits from this continuation
- `6f9d346acaf05c6f92aba4dae62d48bfddc9b61f` — link safe evidence URLs wherever they appear in PDF tables.
- `ff1b7795f8311356c92ba7599506a203ed3578f2` — test real PDF URI annotations and reject unsafe links.

## Validation status — do not overstate
- Prior head `5c4bfebfe0249cb8eda813ccb123783b07dea654`: CodeQL succeeded; Tests failed on all three Python versions for the evidence URL regression above.
- New head after this continuation: `ff1b7795f8311356c92ba7599506a203ed3578f2`.
- At the last check, GitHub returned no workflow runs and no combined status entries for the new head. Therefore the new fix is **not CI-validated yet**.
- PR mergeability was observed as transiently false and then true; current PR remains draft. Recheck live state.
- No merge or deployment was performed. Main remains untouched.

## Next actions
1. Recheck PR head SHA and Actions for this exact head.
2. If no workflow starts, investigate whether the connected GitHub integration's write mechanism suppresses push-triggered Actions; do not claim CI success or rely on prior-head runs.
3. When CI is available, inspect all matrix logs and require all tests and CodeQL to pass on the exact head.
4. Review the resulting PDF annotations using a PDF parser or rendered output; automated marker checks are not visual QA.
5. Continue review of the 34-file PR for scope, financial-engine regressions, backward compatibility, and customer-facing RTL.
6. Hosted Arabic PDF QA remains outstanding. Source catalog remains discovery metadata only; no data ingestion or commercial reuse is certified.
7. Keep PR #92 draft and unmerged until the release gates are satisfied.


## Continuation update — 2026-12-09 (IRR precision)
- Rechecked live PR #92, main, latest commits, and CI before making changes. PR remained open/draft/unmerged; main SHA remained `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`; the then-current PR head was `f2e92e6ae7af66d9eb5542cc55a07dd98c6a6a65`.
- Confirmed the exact then-current head had successful GitHub Actions Tests on Python 3.11/3.12/3.13 and successful CodeQL. These results do not validate subsequent commits.
- Found a floating-point cancellation weakness in the IRR root evaluator: it used ordinary `sum` despite the module already importing `math.fsum` and using it for NPV. For cash flows `[-1e16, 1.0, 1e16]`, ordinary summation can erase the small positive term and incorrectly classify the NPV at a zero discount rate as exactly zero.
- Changed the log-scaled IRR evaluator to use compensated `fsum`.
- Added regression test `test_irr_uses_compensated_summation_for_near_cancelling_cash_flows`, asserting a positive non-zero IRR and near-zero NPV at the returned rate.
- Commits: `b80758bd671ada4029b77ae27bc991fddc757ae6` (engine) and `dc3d14bf9c2a621c1ebbe2ce6ec5894d59eaefe6` (regression test).
- **Validation pending for these new commits:** do not infer success from the prior head's CI. Check the latest PR head and require fresh Python matrix, coverage, dependency audit, and CodeQL runs.
- Hosted Arabic PDF visual QA remains a separate outstanding release gate. Keep PR #92 draft and unmerged until all release gates pass.


## Latest continuation — 2026-12-09 (cancellation-safe NPV/IRR)
- Rechecked the live repository, PR #92, branch comparison, and CI before this continuation. PR #92 remains open, draft, unmerged; main SHA is `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`.
- The previous attempt to fix IRR with `fsum` alone was **not sufficient**. Fresh CI exposed the weakness: log-domain terms computed as `log(abs(cash_flow)) - year * log_factor` lost the tiny difference between nearly equal large values, and `exp(mid) - 1` lost precision for rates near zero.
- Reworked the shared NPV/IRR summation:
  - Normalize cash flows by their largest absolute value before applying discount factors.
  - For normalized exponential terms close to one, split `exp(delta)` into `1 + expm1(delta)` and pass the parts to `fsum`, preserving the small correction during near-cancellation.
  - Calculate NPV magnitude in log space after the stable signed sum, retaining overflow protection.
  - Convert the solved log discount factor to IRR with `expm1`, avoiding cancellation in `exp(x)-1` for very small rates.
- Regression case `[-1e16, 1.0, 1e16]` now asserts an IRR close to `5e-17` and a near-zero NPV at the returned rate.
- Code commits: `d76000e967bb3b838fd0086aa10ca152a752a428` (stable shared NPV/IRR evaluator) and `1544317fada673035424ac54c27e966741351193` (regression assertions).
- CI for exact code head `1544317fada673035424ac54c27e966741351193`:
  - Tests run [#972](https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48349736480): **303 tests passed** on Python 3.11, 3.12, and 3.13; dependency audit and compilation passed; core branch coverage **89%**, above the configured 85% gate.
  - CodeQL run [#529](https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48349736565): **success**.
- This handoff update is documentation-only; it will create a new PR head and must itself receive fresh CI before being treated as the fully validated latest head.
- Hosted Arabic PDF visual QA remains outstanding. Automated tests do not verify Arabic shaping, bidi ordering, page breaks, fonts, or deployed visual rendering. Source catalog remains discovery metadata, not live data ingestion.
- Keep PR #92 draft and unmerged; no deployment or merge has been performed.


## Latest continuation — 2026-12-09 (DSCR transparency)
- Rechecked the live repository and PR #92 before editing. PR remains open, draft, unmerged; main SHA remains `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`.
- Identified a decision-reporting gap in `core/financing_model.py`: the output exposed the arithmetic mean of annual DSCR ratios as `average_dscr`, but did not separately expose the period-wide ratio of total CFADS to total debt service.
- Added backward-compatible output fields:
  - `aggregate_dscr`: total CFADS over years with scheduled debt service divided by total scheduled debt service; `None` when no debt service is scheduled.
  - `average_dscr_method`: explicitly documents that `average_dscr` is the arithmetic mean of annual DSCR ratios.
- The current debt schedule is level-payment amortizing, so the arithmetic mean and aggregate ratio coincide when the same years are included. The two outputs are intentionally explicit to avoid semantic ambiguity and to support future variable-payment schedules without changing the existing field's meaning.
- Added regression tests for both definitions, the level-payment equivalence, and the documented method string.
- Commits: `0cafbb962af4e2d885d0f691f71929cbfd9b360f` (financing output), `77321fbb201ce83b08beeb3278320a337aa70a5d` (initial test addition), `7a5ae626ba731d51bb37ee1735dc1cac221529b2` (final corrected test semantics).
- Exact code head `7a5ae626ba731d51bb37ee1735dc1cac221529b2` validation:
  - Push Tests run [#979](https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48351035661): **304 tests passed** on Python 3.11, 3.12, and 3.13; dependency audit and compilation passed; core branch coverage **89%** against the 85% gate.
  - Push CodeQL run [#536](https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48351035702): **success**.
  - Per-version logs confirm 304 tests and 89% coverage on all three versions.
- This handoff documentation update changes the branch head and requires fresh CI on the resulting head. Do not treat the above runs as validation of the docs-only successor commit.
- Hosted Arabic PDF visual QA remains outstanding. The source catalogue is still discovery metadata, not live data ingestion or a commercial data license.
- Keep PR #92 draft and unmerged; no merge or deployment was performed.


## Latest continuation — 2026-12-09 (bilingual DSCR presentation)
- Rechecked PR #92, main, and existing workflows before continuing. The PR remains open, draft, unmerged; base main is `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`; prior branch head `37cd386c40e2c01dba529edb92f8ea88b8bce3ec` had 48 commits ahead and 0 behind.
- Followed the previously added `aggregate_dscr` into the actual customer-facing Streamlit view and found that the UI and exported report summary still showed only average DSCR. This meant the new calculation was not visible to a client.
- Updated `app.py` to display four financing metrics, with distinct bilingual labels for:
  - Minimum DSCR.
  - Average annual DSCR (arithmetic mean).
  - Period aggregate DSCR (total CFADS / total debt service).
- Added explanatory Arabic/English captions that define both averages and preserve the lender-specific CFADS caveat.
- Added aggregate DSCR and clarified average DSCR labels to the financial report summary, which feeds the PDF/Excel exports.
- Added an AppTest smoke regression intended to verify both metric labels and their definitions in Arabic and English when a loan is entered.
- Commits: `03b0268e7f77db422ef6887a5f39e15ca35303eb` (UI and report summary), `4127b4946ab3c03d87842ac2552e429fdc7821be` (bilingual UI regression test).
- README financing documentation updated to describe both DSCR outputs and their current level-payment equivalence.
- Exact PR head `398790fa7dd383ea21dbcc9089a392dd93a984ac` validation completed: PR Tests run [#988](https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48363148059) and matching push Tests run [#987](https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48363138852) each passed **305 tests** on Python 3.11, 3.12, and 3.13, with **89% core branch coverage** (85% minimum); dependency audit and compile passed. PR CodeQL [#545](https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48363148126) and push CodeQL [#544](https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48363139210) both succeeded. The new bilingual AppTest is included in the 305 passing tests.
- Hosted Arabic PDF visual QA remains outstanding; no hosted visual verification was performed.
- No merge, deployment, external contact, or financial/legal commitment was made.



## Morning continuation — 2026-12-10

### Live repository audit
- Repository is public, MIT-licensed, default branch `main`; observed current main SHA: `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`.
- Latest open PR is #92, still draft, open, mergeable, and unmerged. Head: `e62280d08a1fa8ba11abc43c0420df9705789263`; base: `main` at the SHA above.
- PR #92 is 53 commits ahead and 0 behind according to the PR description's latest recorded comparison; re-run compare before any release decision.
- Latest exact-head Actions observed for `e62280d08a1fa8ba11abc43c0420df9705789263`: Tests run #989 and CodeQL run #546 completed successfully. The immediately preceding head also had successful runs. Main's current CI status must be checked independently before merge.
- Main's recent history includes validated operating CFADS and asset useful-life/depreciation corrections. Do not duplicate these changes without a new failing case.

### Priority decision
- The PR already contains a substantial evidence provenance and decision-readiness workflow, country-filtered official source discovery metadata, finance/risk and reporting changes, and extensive regression coverage. Its source registry remains discovery metadata, not live data ingestion.
- The highest release blocker remains hosted Arabic PDF visual QA. Automated tests do not establish Arabic shaping, bidi order, font availability, pagination, or hosted rendering. This cannot be honestly closed by code inspection alone.
- The PR description records 305 passing tests across Python 3.11/3.12/3.13, 89% core branch coverage against an 85% gate, and successful dependency audit/compilation and CodeQL on the exact current head. These are CI-reported outcomes, not tests rerun locally in this session.
- No merge, deployment, external communication, data ingestion, or licensing assertion was made.

### Next-run instructions
1. Recheck main, PR #92 head SHA, open PR inventory, compare counts, and exact-head Tests/CodeQL before changing anything.
2. Obtain a real hosted PDF generated from clearly synthetic Arabic and mixed Arabic/English content. Inspect rendered pages for glyph shaping, RTL order, table alignment, clipping, font substitution, page breaks, and clickable safe URLs; record screenshots or a reviewer checklist without exposing customer data.
3. If hosted QA finds a defect, reproduce it in a deterministic unit/integration test, fix it on the PR branch, and require fresh CI for the resulting exact head.
4. If visual QA cannot be performed because hosted app access or a generated report is unavailable, keep PR #92 draft and unmerged; record the precise missing artifact/access rather than weakening the release gate.
5. After release gate completion, review all PR changes and exact-head CI, then compare again and verify head SHA immediately before any authorized merge. Confirm fresh CI on main afterward.



## Evening continuation — 2026-12-10

### Live audit and exact-head CI
- Rechecked open PR inventory, recent commits, branch comparison, README, deployment guide, hosted PDF QA checklist, PR reviews, and Actions.
- PR #92 remains open, draft, mergeable, and unmerged. Base `main`: `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`. Comparison: 54 commits ahead, 0 behind.
- Current PR head at audit: `45ca0bb16083ff1ce8d469482dcedd00c100d1ab`.
- Exact-head push Tests run [#991](https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48490839012) succeeded. All three Python matrix jobs (3.11, 3.12, 3.13) completed, including dependency audit, compilation, unit tests, and coverage gate.
- Exact-head push CodeQL run [#548](https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48490839003) succeeded. Job details were inspected; all jobs/steps completed successfully.
- Main's latest observed push CI remains Tests #774 and CodeQL #452, both successful. No main code changes were made.
- PR #92 description was refreshed with the current 54-commit comparison, exact head/base SHAs, exact-head workflow links, and explicit data/licensing boundaries. The description-only update did not change the code head.

### Review findings and release gate
- No submitted PR reviews or inline review threads were present at this check.
- Re-read `docs/ARABIC_PDF_HOSTED_QA.md` and `docs/STREAMLIT_DEPLOYMENT.md`. The hosted app procedure requires an actual generated synthetic Arabic PDF, opening it in a PDF reader, and recording visual outcomes for shaping, bidi order, mixed-script values, digits, clipping, pagination, embedded DejaVu Sans, and English layout.
- Browser-control capability for opening the deployed app and downloading a report was not available in this run. Therefore no hosted PDF was generated or visually inspected; this gate remains open.
- Source registry remains discovery metadata, not live data ingestion. Dataset reuse permissions remain unverified per dataset.
- No merge, deployment, external message, payment, or licensing assertion was made.

### Next-run instructions
1. Recheck live PR #92 head and main before any action; prior SHA values are historical until verified.
2. Complete hosted PDF visual QA only with an actual synthetic-data PDF from the deployed app. Save a redacted QA record; do not mark complete from CI alone.
3. If hosted browser/report access remains unavailable, document the precise access limitation and keep the PR draft.
4. Once visual QA passes, perform a full PR diff review, confirm exact-head CI, verify head/base SHA immediately before merge, then confirm fresh CI on main.
5. Do not duplicate the financial-engine, DSCR, evidence provenance, or customer-journey work already present in this PR without a newly reproduced defect.


## Morning continuation — 2026-12-10 (live audit and release-gate verification)

### Live repository audit
- Repository metadata confirms public repository `asnd79/arabic-feasibility-ai`, default branch `main`, and admin/maintain/push permissions for the connected account.
- Open PR inventory: PR #92 only. It remains open, draft, mergeable, and unmerged.
- PR head: `bcfba739c158a1d42c505b908f601adbc4cc46d2`; base/main: `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`.
- Fresh comparison: 55 commits ahead, 0 behind. No new commits were found on main; latest main commit remains `ff57f3d`.

### Exact-head CI verification
- Push Tests run #993: success on Python 3.11, 3.12, and 3.13. Each matrix job completed dependency audit, Python compilation, unit tests, and core branch coverage reporting.
- Push CodeQL run #550: success; analysis job and all steps completed.
- PR Tests run #994: success on Python 3.11, 3.12, and 3.13; all matrix steps completed.
- PR CodeQL run #551: success; analysis job and all steps completed.
- These four runs are tied to the exact PR head above. Main's latest observed push runs remain Tests #774 and CodeQL #452, both successful; no main code change was made.

### Engineering review and unresolved gate
- Re-read the hosted PDF QA checklist, financial-model assumptions, financing model and tests, project import/export implementation, and project schema.
- Confirmed the financing view passes operating CFADS derived from NOPAT + depreciation − change in working capital, excluding salvage proceeds and final working-capital release; post-project debt service is represented with zero project CFADS rather than omitted.
- Confirmed project JSON import/export remains bounded, allow-listed, rejects duplicate keys, and accepts schema versions 1 and 2 with migration defaults. No compatibility regression was identified in this read-only review.
- The hosted PDF checklist requires an actual synthetic Arabic/English report opened in a PDF reader and visual checks of glyph shaping, bidi order, mixed-script labels, digits, wrapping, clipping, page breaks, embedded font, and English layout.
- Attempted to use the connected browser tab context, but browser access failed because the originating browser context was unavailable. No hosted PDF was generated or visually inspected. This remains a release blocker; do not mark it passed from CI.
- Source registry remains discovery metadata only. Dataset endpoint access and commercial reuse rights remain unverified; do not ingest or redistribute based on the catalogue alone.

### Decisions and next run
1. Keep PR #92 draft and unmerged; do not weaken the hosted PDF visual QA gate.
2. Obtain browser access in the originating connected browser context or another authorized test route, generate a synthetic-data PDF from the deployed Streamlit app, and record actual visual outcomes.
3. If visual QA reveals a defect, reproduce it in a deterministic test, fix it on the PR branch, and require fresh CI on the resulting exact head.
4. After hosted QA passes, perform a full diff review and exact-head check; immediately before merge, verify head/base SHAs and all required checks, then verify fresh CI on main.
5. Avoid repeating the already reviewed financing/CFADS, DSCR, project persistence, and evidence-provenance work unless a new reproducible defect is found.

No merge, deployment, external communication, payment, data ingestion, or licensing assertion was made in this session.



## Midday continuation — 2026-12-10

### Live state and CI verification
- Rechecked repository metadata, default branch, main ref, active branch ref, open PR inventory, PR #92 metadata, hosted PDF QA checklist, and the latest handoff before this run.
- Repository remains public with default branch `main`; current main SHA: `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`.
- PR #92 remains open, draft, mergeable, and unmerged. Current branch: `feature/evidence-provenance-main-sync-20261208`; exact head at audit: `bcfba739c158a1d42c505b908f601adbc4cc46d2`; base SHA unchanged. The live PR metadata reports 55 commits ahead; branch ref was independently checked against the same head SHA.
- Exact-head push workflows for `bcfba739c158a1d42c505b908f601adbc4cc46d2`: Tests run #993 and CodeQL run #550 both completed successfully. This confirms those two workflows on the exact head, not hosted visual PDF correctness.
- Open PR inventory returned PR #92 as the active open PR. The previously closed PR #91 remains closed and was not reopened.

### Technical review performed
- Re-read `core/reporting.py`, `tests/test_reporting.py`, `requirements.txt`, `docs/ARABIC_PDF_HOSTED_QA.md`, and the app's report-generation call sites at the current PR branch.
- Confirmed existing automated coverage for: safe clickable HTTP(S) evidence URLs and rejection of unsafe schemes; Excel formula-injection protection including Unicode whitespace; Arabic dependency/font failure handling; Arabic text detection inside English reports; PDF generation and multi-page schedules; Excel RTL worksheet metadata; evidence provenance and licensing-status export; and financial interpretation input validation.
- No new deterministic defect was established by this read-only review. No speculative source or financial-model changes were made merely to increase commit count.
- No tests were executed locally in this run. CI results above are GitHub-reported exact-head workflow outcomes.

### Release blocker and access limitation
- Re-read the hosted QA procedure. It requires an actual synthetic-data PDF generated from the deployed Streamlit app and inspection in a PDF reader for Arabic shaping, bidi ordering, mixed Arabic/Latin strings, digit rendering, table wrapping, clipping, pagination, embedded DejaVu Sans, and English layout.
- Attempted to use the connected browser context, but the browser service returned: `Browser access requires the originating browser context. Open ChatGPT in the browser with the connected extension and try again.`
- Consequently, no hosted PDF was generated, downloaded, opened, or visually inspected. The visual QA gate remains **not completed**. Do not infer it from CI or source inspection.
- PR #92 remains draft and unmerged. No deployment, external communication, payment, live-data ingestion, or licensing claim was made.

### Next-run handoff
1. Recheck current PR #92 head/base refs and exact-head CI; the SHA above is historical after any subsequent push.
2. Complete hosted PDF QA with the connected browser context or an actual generated synthetic-data PDF supplied through an accessible route. Record actual pass/fail observations; do not mark complete without opening the file in a PDF reader.
3. If QA reveals a reproducible rendering defect, add a deterministic regression test, fix on the PR branch, and require fresh Tests and CodeQL on the resulting exact head.
4. If visual access remains unavailable, keep PR #92 draft and unmerged and preserve this exact blocker.
5. After the release gate is closed, perform a full PR diff review and recheck comparison/head SHA immediately before any merge; verify fresh CI on main afterward.
