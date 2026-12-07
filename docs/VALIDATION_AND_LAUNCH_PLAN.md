# Validation and launch plan — next phase

This plan is the acceptance checklist for the dedicated testing and release stage. A successful unit-test workflow alone is not a production launch approval.

## 1. Financial calculation validation

- Reconcile NPV, IRR, payback, working capital, depreciation, replacement capex, loan amortization, CFADS, and DSCR against independently calculated reference cases.
- Include zero-rate, negative-profit, long-horizon, high-growth, terminal-sale, and multiple-sign-change cases.
- Confirm annual/monthly model differences are explained and never silently reconciled.

## 2. Market and evidence validation

- Use at least one independently verified dataset for each material market claim.
- Confirm publisher, dataset identity, geography, unit, reference period, methodology, retrieval date, freshness, and reuse permission.
- Test stale sources, missing sources, client inputs, assumptions, AI interpretations, and contradictory sources.
- Independently check top-down and bottom-up TAM/SAM/SOM arithmetic and the reasonableness of market boundaries.

## 3. Country legal and tax validation

- Obtain current official Egypt and Saudi legislation and guidance for each tested activity.
- Validate entity type, investor status, location, activity, tax basis, effective dates, VAT/tax treatment, labor, licensing, and environmental obligations with qualified local reviewers.
- Do not ship prefilled tax rates or legal conclusions without dated official sources and documented approval.

## 4. Report and usability validation

- Generate Arabic and English PDF/Excel reports for manufacturing, agriculture, services, and multi-crop examples.
- Inspect Arabic shaping, right-to-left layout, mixed Arabic/Latin labels, table wrapping, page breaks, long URLs, and embedded fonts on the hosted target environment.
- Confirm PDF and Excel figures reconcile exactly to the on-screen model and that nested evidence metadata exports safely.

## 5. Security and commercial readiness

- Implement and test authentication, authorization, tenant isolation, secure storage, backups/restores, secrets management, audit logging, retention/deletion, and incident response.
- Test that one customer cannot access another customer's projects, evidence, exports, or identifiers.
- Review privacy notices, vendor terms, payment flows, and support operations before accepting real customer data or payments.

## 6. User acceptance

- Run blinded sample studies with a qualified feasibility-study reviewer.
- Compare model outputs against an independently prepared study.
- Record defects by severity, reproducibility, affected model, and remediation commit.
- Require explicit human sign-off for each study before client delivery.

## Release gate

Do not publish a paid hosted product until:
- All supported Python CI jobs and security scans pass on the exact release commit.
- Core branch coverage remains at or above the repository threshold.
- No unresolved critical/high-severity security or calculation defects remain.
- Country tax/legal profiles have dated specialist review.
- Hosted Arabic PDF visual QA passes.
- Customer-data isolation, backup restore, deletion, and incident procedures are verified.
- A complete fictional end-to-end project has been run from input through evidence review and report export.

The present development branch is a reliability foundation, not a production SaaS release. No deployment or customer-data migration is authorized by this document.
