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

## Current validation status
- Parent PR #92 head at the start: `a5a07477e215483a210d93e1f54eb0199235b78f`; its Tests and CodeQL succeeded on that exact SHA.
- New code/test/doc commits: `202e5ad872f47996e6c370aaa466cf55118666d9`, `02f5695e7aaff01ae8192189a2f1c09a183fba67`, `29bd8205129820f02d10da460f0d02abbff9562d`.
- This work is not yet CI-validated. The repository workflows only run pull-request checks for PRs targeting `main`, and push checks only on `main`, `feat/**`, and `feature/**`. A temporary `fix/**` stacked branch did not trigger workflows. This handoff is placed on a `feature/**` branch to trigger the configured push checks.
- Require Tests on Python 3.11/3.12/3.13, coverage, dependency audit, and CodeQL on the exact new head before merging this work into the parent feature branch.
- Do not merge to `main`; keep PR #92's separate hosted Arabic PDF visual QA gate outstanding.

## Next actions
1. Confirm fresh Tests and CodeQL runs for the exact `feature/risk-scenario-validation-20261210` head.
2. Inspect any failed job logs and repair before considering merge.
3. Open/maintain a stacked PR targeting `feature/evidence-provenance-main-sync-20261208`.
4. After checks pass, merge only into the parent feature branch, then verify PR #92 receives fresh checks on its updated head.
