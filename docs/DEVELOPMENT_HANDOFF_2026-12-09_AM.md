# Development handoff — 2026-12-09 morning

## Governing principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Live repository state checked
- Repository: `asnd79/arabic-feasibility-ai`
- Default branch: `main`
- Active proposal: [PR #92 — Add evidence provenance and decision-readiness workflow (main-based)](https://github.com/asnd79/arabic-feasibility-ai/pull/92)
- PR #92 is open, draft, unmerged; latest observed head: `66ac29a783f90b0c17d2a0dec7174c97ff4c2b0f`.
- PR #92 targets main at `ff57f3dffd4aca78a8cfc13c00ad1f277ca32c3f`.
- Earlier PR #91 is closed without merge; PR #92 is the clean main-based reconstruction. Do not revive or merge #91.
- No reviews or inline review threads were recorded on PR #92 at the time of inspection.
- The repository remains public. No deployment or merge was performed.

## Work completed in this run
1. Re-read the product north-star issue #90, source provenance docs, source registry, validation helpers, customer-facing evidence workflow, and prior handoff.
2. Inspected current PR #92 and its diff. Confirmed the source registry is discovery metadata only, not live data ingestion; all 12 entries retain conservative access/reuse statuses.
3. Inspected the first CI attempt on PR #92. CodeQL passed, but all three Python matrix jobs failed on the same regression:
   - `tests.test_reporting.TestReportExports.test_evidence_source_urls_are_clickable_in_pdf_and_excel`
   - PDF evidence-register values were rendered as ordinary Paragraph text. Excel hyperlinks were handled, but the PDF table path did not create a clickable link annotation.
4. Fixed `core/reporting.py` in commit `66ac29a783f90b0c17d2a0dec7174c97ff4c2b0f`: evidence fields named `Source URL` and `License / terms URL` now render as clickable PDF links only when `_is_safe_http_url` accepts the value. Other values remain escaped ordinary text. The check rejects unsafe schemes, embedded credentials, malformed ports, and whitespace.
5. This was a targeted regression fix; no financial formula or source status was changed.

## CI status — must recheck before any release decision
For head `66ac29a783f90b0c17d2a0dec7174c97ff4c2b0f`:
- Tests run #48245467819 — queued at last check.
- CodeQL run #48245467855 — in progress at last check.
- Earlier run #48170317763 failed all Python versions solely on the PDF URL assertion described above; 302 tests ran in each matrix job before that single failure.
- Earlier CodeQL run #48170317492 passed.
- Do not mark the current head validated until both new runs complete successfully. If tests still fail, fetch job logs and fix root cause.

## Remaining priorities
1. Recheck both CI runs for the exact current PR head SHA.
2. If passing, review PR #92 diff for scope/regressions and ensure the PDF hyperlink assertion is truly testing a PDF link annotation, not only incidental raw bytes. Consider a focused assertion for safe and unsafe links.
3. Confirm the PR mergeability state and base SHA again. Keep draft until complete review; no merge unless release gates are satisfied.
4. Keep source catalog statuses conservative. No dataset is considered ingested or commercially reusable without tested access and verified terms.
5. Hosted Arabic PDF visual QA remains outstanding (issue #42); automated generation tests do not replace inspecting an actual hosted output.
6. Main branch protection remains a maintainer settings task (issue #45); integration cannot configure branch rules here.
7. No real customer interviews, paid conversion, retention, or willingness-to-pay evidence has been collected. Do not claim traction.

## Evening-session instruction
Start by fetching the live PR #92 head and CI state. If CI is green, perform a careful code review and strengthen PDF hyperlink tests if needed. If CI is red, inspect full logs and fix the actual cause. Do not duplicate the fix already committed. Keep the main branch untouched and leave PR #92 unmerged unless every gate is proven.
