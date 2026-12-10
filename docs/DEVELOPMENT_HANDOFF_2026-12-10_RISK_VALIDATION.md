# Development handoff — probability-weighted scenario validation

## Governing principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Change
This branch contains a focused hardening of `core/risk_analysis.py`:
- Scenario cash flows must begin with a strictly negative initial investment.
- Scenario horizon is bounded to 1–100 operating years, matching the project's supported horizon.
- Probabilities whose entered total is within the configured tolerance of 1 are normalized before risk metrics are calculated.
- Both `entered_probability` and normalized `probability` are preserved per scenario; `probability_total` remains the entered total.
- Regression tests cover tolerated drift, invalid initial investments, horizon bounds, and extreme finite NPV dispersion.
- `docs/PROBABILITY_WEIGHTED_RISK.md` explains the calculation and audit semantics.

## Exact-head validation completed
- Parent PR #92 head at the start: `a5a07477e215483a210d93e1f54eb0199235b78f`; Tests and CodeQL succeeded on that exact SHA.
- New code/test/doc commits: `202e5ad872f47996e6c370aaa466cf55118666d9`, `02f5695e7aaff01ae8192189a2f1c09a183fba67`, `29bd8205129820f02d10da460f0d02abbff9562d`.
- Added this handoff on `feature/risk-scenario-validation-20261210` at `bcae38b6aabb0c6bb7398029ac9f1225b1cc90ff`.
- Exact-head Tests [run 48616879169](https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48616879169): **success** on Python 3.11, 3.12, and 3.13; dependency audit, compilation, unit tests, and the configured branch-coverage threshold passed in all three jobs.
- Exact-head CodeQL [run 48616880123](https://github.com/asnd79/arabic-feasibility-ai/actions/runs/48616880123): **success**.
- Fast-forwarded the parent feature branch from `a5a07477e215483a210d93e1f54eb0199235b78f` to `bcae38b6aabb0c6bb7398029ac9f1225b1cc90ff` after those checks passed.
- Temporary validation PR #93 was closed without merging. The validated commits now form part of PR #92's head; PR #92 remains open, draft, and unmerged.
- Fresh push and pull-request checks for the updated PR #92 head were triggered. Recheck their completion on the exact final head before any later integration decision.
- Do not merge to `main`; hosted Arabic PDF visual QA remains a separate outstanding release gate.

## Next actions
1. Confirm the fresh Tests and CodeQL checks on the latest PR #92 head SHA.
2. Inspect any failed job logs and repair before considering further integration.
3. Complete hosted Arabic PDF visual QA using a real PDF from the deployed application and synthetic data.
4. Continue review of financial/reporting integration without weakening existing evidence or calculation contracts.
