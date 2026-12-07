# Market sizing, commercial readiness, and deployment boundaries

## Market sizing controls

The market-sizing engine supports top-down and bottom-up TAM/SAM/SOM calculations. Each numeric input must be explicitly classified as sourced, client-provided, or an analyst assumption. Sourced inputs must link to a valid sourced evidence record. Client inputs and assumptions remain visible as such and are never silently promoted to verified observations.

The formulas are conditional arithmetic, not independent market research. The model does not infer target-segment shares, customer counts, attainable share, willingness to pay, competitor market share, or demand. The analyst must document units, geography, period, and methodology in the study narrative and substantiate material claims.

## Live market data boundary

No live market-data connector is currently shipped. The registry contains official discovery pages; a documented API indicator is not proof of a working endpoint, credentials, stable schema, or commercial reuse rights. Each future connector must pass endpoint, authentication, rate-limit, field/unit, freshness, licensing, and failure-mode tests before the app can label a value current. Until then, analysts must import or enter source-backed values and preserve their evidence records.

## What is implemented now

- Local project JSON export/import with allow-listed fields and validation.
- Evidence records, source registry, freshness and review checks.
- Claim-level market, technical, operational, and legal/regulatory section structure.
- Annual project cash flow with optional replacement capex schedule.
- Analyst-defined probability-free project stress scenarios.
- Country tax profile validation requiring effective date, source, and reviewer.
- PDF/Excel exports and automated PDF structure/font tests.

## What is not yet a hosted commercial service

The current Streamlit application does not provide authenticated customer accounts, tenant isolation, cloud database persistence, payment/subscription handling, encrypted server-side document storage, formal retention/deletion controls, or a reviewed privacy/data-processing program. Portable JSON files are not a substitute for these controls. Do not upload real customer financial, identity, or commercially sensitive documents to a public demo.

Before paid launch, implement and independently review:
1. Authentication, MFA option, password/session policy, and account recovery.
2. Tenant-scoped authorization on every project, report, and file operation.
3. Server-side database with backups, restore tests, encryption in transit and at rest, and key management.
4. Secrets management, audit logging, rate limits, abuse protection, and dependency/security monitoring.
5. Data retention, export, deletion, privacy notice, processor/vendor terms, and incident response.
6. Production deployment, monitoring, error reporting, and a tested recovery procedure.

These are intentionally deferred to the dedicated security, testing, and launch phase. Do not claim SaaS readiness until these controls are implemented and verified.


## Market-sizing input template

The Study quality tab accepts a JSON object with this shape. Replace every placeholder with project-specific, unit-consistent inputs; do not use the sample labels as market facts.

```json
{
  "method": "top_down",
  "currency": "EGP",
  "period": "FY2026",
  "inputs": {
    "total_market_value": 0,
    "target_segment_share": 0,
    "serviceable_geography_share": 0,
    "attainable_share": 0
  },
  "input_types": {
    "total_market_value": "analyst_assumption",
    "target_segment_share": "analyst_assumption",
    "serviceable_geography_share": "analyst_assumption",
    "attainable_share": "analyst_assumption"
  },
  "evidence_by_metric": {}
}
```

For a sourced metric, change its classification to `sourced` and link one or more canonical evidence record IDs. The market-sizing engine reports sourced-input coverage separately from evidence eligibility; the quality gate will not treat unreviewed or stale evidence as eligible.
