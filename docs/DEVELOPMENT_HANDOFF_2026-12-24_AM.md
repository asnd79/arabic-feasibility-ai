# Development handoff — 2026-12-24 morning

## Governing principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Verified repository snapshot (2026-12-24 08:36 Cairo)
- Repository: `asnd79/arabic-feasibility-ai`; public; connected account has admin/push permissions.
- Default branch: `main`.
- Current main HEAD: `606966833244ade420bc6e9979f98f68eceaad9e` (commit: update pip-audit, 2026-12-22).
- Current open PRs returned by GitHub: #100, #97, #95, #94, #92. PR #96 and #98 are merged.
- Current requirements.txt on main: `Pillow>=13.0.0,<14.0`.
- Current requirements-dev.txt: includes requirements.txt, coverage>=7.4,<8.0, pip-audit>=2.10.1,<3.0.
- Main push CI at HEAD: Tests run #51139927678 failed; CodeQL run #51139927576 succeeded.

## Security finding — Pillow CVE-2026-137940
- GitHub Advisory Database GHSA-rr9w-vmjp-9cg9 was checked 2026-12-24: affected versions <=13.0.0; patched versions explicitly listed as None. Advisory: https://github.com/advisories/GHSA-rr9w-vmjp-9cg9
- Upstream source fix is merged in Pillow PR #10641: https://github.com/python-pillow/Pillow/pull/10641
- The source fix is not yet published as a Pillow release according to the advisory. Upstream release tracker schedules Pillow 13.1.0 for 2027-01-02: https://github.com/python-pillow/Pillow/issues/10276
- Do not infer that a merged upstream source patch equals an available patched PyPI package.
- Existing repository issue #99 tracks the finding: https://github.com/asnd79/arabic-feasibility-ai/issues/99

## PR #100 — premature dependency floor
- PR: https://github.com/asnd79/arabic-feasibility-ai/pull/100
- Head: `d22fff95014fff14c85ffa937682004778e738bf`; base main at `606966833244ade420bc6e9979f98f68eceaad9e`.
- Proposed change: `Pillow>=13.1.0,<14.0`.
- Exact-head pull_request workflows: CodeQL run #51403481961 succeeded; Tests run #51403481820 failed.
- Failure reproduced from job log for Python 3.11 (same dependency-install step failed on 3.12 and 3.13): pip cannot find `Pillow<14.0,>=13.1.0`; available versions ended at 13.0.0. Dependency audit, compileall, unit tests and coverage were skipped.
- A detailed blocking comment was added to PR #100 (comment ID 8023715974). GitHub rejected REQUEST_CHANGES because the connected account is the PR author; no formal review was submitted.
- Do not merge PR #100. The dependency floor is un-installable on the current package index and unsupported by the official advisory as a patched version.

## Safe next actions
1. Review application source and runtime dependencies for any imports/calls to `PIL.ImageMath`, `ImageMath.eval`, `lambda_eval`, or `_imagingmath`; document exact searched paths and results. Search-index no-result alone is not sufficient proof of non-reachability.
2. If the vulnerable ImageMath path is demonstrably unreachable, consider a narrowly scoped temporary exception for CVE-2026-137940 only, with a clear removal condition and a regression guard that prevents introduction/use of ImageMath. Do not add a blanket audit ignore. If reachability cannot be established, retain the failing audit gate.
3. Do not change Pillow floor until the official advisory lists a patched release and that version is installable from the configured package index.
4. After the upstream release is published, update the dependency floor and remove any temporary exception in the same change; run pip-audit, compileall, unit tests and coverage on Python 3.11/3.12/3.13 plus CodeQL on the exact PR head.
5. Revisit PR #95/#97 integration ordering and the pending PDF/Excel Arabic/English QA only after the security gate is accurately handled.

## Scope and claims
- No change was made to main, runtime application code, financial formulas, or dependency declarations in this run.
- No PR was merged and no deployment was made.
- No full local test suite or hosted visual QA was performed.
- No customer data, external communications, payments, or contractual commitments were used.
