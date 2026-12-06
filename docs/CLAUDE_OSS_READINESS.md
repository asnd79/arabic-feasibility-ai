# Claude for Open Source — Readiness Record

**Last reviewed:** 2026-12-06 (engineering evidence refreshed)  
**Repository:** https://github.com/asnd79/arabic-feasibility-ai  
**License:** MIT (OSI-approved)

This file is an evidence checklist, not a claim of acceptance or eligibility. Anthropic makes the final decision.

## Project snapshot

- Public repository focused on Arabic-language feasibility studies and financial analysis.
- Streamlit application with financial calculation modules, project input/output, and report-generation dependencies.
- Automated unit tests, Python compilation, and bilingual Streamlit startup checks run through GitHub Actions.
- The current CI matrix covers Python 3.11, 3.12, and 3.13.
- The current main-branch CI run passed 109 tests on each of those three Python versions after the monthly cash-flow engine, agriculture unit-economics model, and bilingual Streamlit tabs were added. Core branch coverage measured 91% on all three Python versions, with an enforced CI minimum of 85%.
- Engineering improvements merged after the initial readiness record include scenario/sensitivity input validation, log-scaled NPV calculations, stable loan-payment calculations, overflow guards, bounded advanced-model horizons, deeply nested JSON rejection, Excel formula-injection protection (including formula-like values after leading whitespace), and dependency compatibility constraints.
- The project includes three illustrative importable profiles (Egyptian factory, Egyptian agriculture, and Saudi services) plus a separate single-crop agriculture input template; all example figures are explicitly fictional. The project JSON schema, field ranges, and migration expectations are documented.
- Dependabot is configured for weekly Python and GitHub Actions updates. CodeQL static analysis runs on pull requests, pushes to `main`, and on a weekly schedule; the first analysis workflow completed successfully and uploaded results. `pip-audit` now audits both runtime and development dependencies in CI on all supported Python versions, and reports no known vulnerabilities on Python 3.11, 3.12, or 3.13. Pillow 13.x is explicitly required to prevent fallback to the vulnerable 12.x line. Python 3.10 was removed from the supported matrix because it resolves to Pillow 12.3.0, which the runtime dependency audit identified with 42 known advisories; Python 3.11–3.13 resolve Pillow 13.0.0 and the audit reports no known vulnerabilities.
- GitHub currently recognizes the repository license as MIT (SPDX: MIT).
- At the last repository check, the project had 0 stars, 0 forks, and one listed contributor. These are transparent early-stage metrics, not evidence of broad adoption.
- Merged engineering PRs include #10–#20, #23–#48, and #51–#67, with #21 and #22 closed after their proposed dependency versions failed the Python 3.10 compatibility checks. PR #34 added the Egyptian agriculture and Saudi services examples; PRs #36 and #37 added contributor templates and architecture documentation; PR #38 hardened Excel formula-injection protection; PR #40 added a 90% core branch-coverage baseline and an 85% CI gate; PR #46 added CodeQL analysis; PR #47 documented the project JSON schema; PR #48 bounded starter-model cash-flow horizons; PR #51 retired Python 3.10 after the Pillow audit; PR #52 added automated runtime dependency auditing; PR #55 documented Streamlit deployment QA; PR #56 hardened project JSON text validation; PR #57 updated contributor workflows; PR #59 expanded the dependency audit to include development tooling; PR #61 added the DejaVu font package and an Arabic PDF font-embedding regression test; PR #65 added a validated monthly unlevered cash-flow engine and independent financial reference cases; PR #66 added a single-crop agriculture operating model with explicit assumptions; PR #67 exposed both models in the bilingual Streamlit interface.

## Program requirements to verify

Anthropic's published Claude for Open Source terms describe a six-month Claude Ultra benefit for accepted applicants. Submission is not a guarantee of acceptance.

General requirements include:
- Applicant is an individual (not applying as a company) and meets the age-of-majority requirement.
- Applicant is legally resident in a location where Claude is available and is not subject to applicable sanctions/export restrictions.
- GitHub account is in good standing and at least two years old.
- Public open-source contribution activity within the preceding 90 days.
- The project uses an OSI-approved open-source license.
- Applicant is not disqualified by the program's employment/relationship restrictions.

**Not yet independently verified for this applicant:** GitHub account creation date; legal-residency and age requirements; any employment/relationship exclusions. Verify these directly before submitting.

## Maintainer-track thresholds

The published program terms describe several alternative project-impact thresholds. At least one would need to be demonstrated for the maintainer track:

- 500+ dependent repositories or 100+ dependent packages; or
- 200,000+ monthly downloads on a public package registry; or
- recognized maintainer/committer status in an established foundation or language project; or
- 100+ pull requests merged by the applicant into public repositories the applicant does not own during the preceding 12 months; or
- 20+ unique external contributors with merged pull requests in this repository during the preceding 12 months; or
- OpenSSF criticality score of at least 0.4.

No evidence currently recorded here establishes that this repository or applicant meets any of those numerical thresholds. The current public repository snapshot shows no stars, forks, package publication, releases, or external contributors; therefore, do not claim the repository meets the maintainer-track thresholds. Do not claim otherwise without verifiable evidence.

Anthropic also describes an ecosystem-impact route that may be considered outside the numerical thresholds. This is discretionary and should not be treated as a guaranteed alternative.

## Evidence to collect before applying

1. Confirm the GitHub account creation date from the account's own public profile/API. This has not yet been verified in the current session.
2. Enable branch protection for `main`: require pull requests, require the four Python matrix checks, and block force pushes/deletion. The repository's current main branch is not protected; the connected GitHub integration cannot change this repository setting.
3. Export or capture verifiable contribution records for the preceding 90 days and preceding 12 months.
4. Record repository traffic, stars, forks, releases, external contributors, and dependency/download data only where the underlying source provides reliable evidence.
5. If publishing a package, use genuine users and registry downloads; never manufacture downloads, dependents, contributors, stars, commits, or pull requests.
6. Prepare an accurate project-impact description (up to the limit shown in the application form) explaining the real user problem, Arabic-language value, active maintenance, tests, roadmap, and intended use of Claude.
7. Submit one complete application using the GitHub account associated with the project. Do not submit duplicate applications to accelerate review.

## Official references

- Program page: https://claude.com/contact-sales/claude-for-oss
- Program terms: https://www.anthropic.com/claude-for-oss-terms

**Integrity rule:** Never buy engagement, use bots, exchange contributions, pad contribution graphs, or misrepresent project metrics. Prefer genuine adoption, useful releases, external feedback, and substantive contributions.
