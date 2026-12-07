# Evidence, jurisdiction, and decision-quality controls

## Purpose and non-claims

The evidence quality module validates provenance fields and analyst attestations. It does **not** crawl URLs, authenticate the publisher, validate the underlying statistic, or certify a project. A record marked eligible is only eligible for qualified human review.

## Required evidence provenance

Every market or technical data point should record:

- Stable record ID, title, publisher, URL, geography, metric, unit, and reference period.
- Publication date and retrieval date.
- Dataset-specific license / reuse terms.
- Explicit analyst attestations that source access, methodology, and licensing were checked. The canonical record uses source_access_checked, methodology_reviewed, and license_reviewed booleans; all three must be true for the quality gate. Reuse eligibility also requires license_status to be open_license_verified or permission_granted. A 'terms_review_required' label is not sufficient.

The quality gate uses a default 730-day publication-age screening window; claim-linked study sections use a more conservative 365-day default. Both are configurable in the underlying functions and are screening thresholds, not universal rules. This is a screening threshold, not a universal rule: structural datasets and legal texts may require different review cycles. Do not silently refresh dates or count a catalog page as the dataset itself.

## Egypt and Saudi source discovery

The data/source_registry.json file lists official discovery portals only. CAPMAS National Data Archive and the GASTAT statistical database are discovery starting points, not verified live feeds. GASTAT's use policy permits reuse subject to attribution and indicator-specific terms; each dataset's conditions still need review. The Saudi national open-data guidance describes portal/API capabilities and dataset licensing. Never infer a reusable API endpoint from a portal URL.

## Tax profiles

No statutory tax rate is preloaded for Egypt or Saudi Arabia. A jurisdiction profile must include jurisdiction, tax basis, rate, effective date, official source title/publisher/URL, reviewer, and review date. The profile is blocked if missing or stale. This is intentional: tax treatment depends on legal entity, activity, exemptions, residency, and current rules. This software does not replace local tax advice.

## Investment decision gate

The gate checks five sections (market, technical, operational, legal, financial), evidence provenance, and a reviewed tax profile. A passed gate means only that the study packet is ready for expert review. It never returns an automatic "invest" decision and does not prove demand, permits, funding, or returns.

## Replacement capital expenditure

The annual cash-flow model accepts one non-negative replacement-capex amount per operating year. It is deducted in the year incurred. Backward-compatible calls default to zero. The model does not infer replacement timing or depreciation/tax shields for replacement assets; analysts must support the schedule and include tax depreciation only after local review.

## Before client issuance

1. Verify each dataset, not just its portal.
2. Record exact geography, unit, time period, methodology, license, and access date.
3. Obtain quotes, customer evidence, supplier capacity, and permit requirements for project-specific assumptions.
4. Have the country tax/legal profile reviewed by qualified local specialists.
5. Reconcile replacement capex, maintenance shutdowns, working capital, and terminal cash flows.
6. Obtain an independent review and sign-off. A green software check is not professional assurance.

## Analyst-defined stress scenarios

The core stress-analysis function recalculates project NPV, IRR, and simple payback after explicit revenue, operating-cost, and replacement-capex shocks. It deliberately assigns no probabilities. Scenario percentages are conditional what-if inputs, not forecasts or evidence of likelihood.


Market sizing formulas are available through core/market_sizing.py and the Study quality tab. Every input is classified as sourced, client-provided, or analyst assumption; sourced values require linked evidence IDs. The result remains an analyst estimate and is not an independent market forecast.
