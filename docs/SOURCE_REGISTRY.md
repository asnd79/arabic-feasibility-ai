# Official source registry

The machine-readable seed is `data/source_registry.json`. It records **12 official discovery points** across Egypt and Saudi Arabia. It is a source catalogue, not a dataset and not a live-data integration. The current entries were reviewed as discovery/landing pages; none is marked as a tested dataset endpoint or commercially reusable dataset.

## Current catalogue

| Country | Institution | Main topics | Registry state |
|---|---|---|---|
| Egypt | CAPMAS | Prices, population, labor, trade, national accounts, industry | Landing page; dataset access and reuse vary by collection |
| Egypt | Ministry of Planning, Economic Development and International Cooperation | National accounts, economic development, investment plans | Landing page; dataset-level terms need review |
| Egypt | GAFI | Investment services, company incorporation, investment zones | Official service pages; activity-specific rules need review |
| Egypt | Industrial Development Authority | Industrial laws, factory licensing, industrial land | Official laws index; applicability needs review |
| Egypt | Ministry of Labour | Labour legislation and occupational safety | Official legislation index; legal applicability needs review |
| Egypt | EEAA | Environmental assessment and permits | Official EIA service/guidance pages; project classification needs authority review |
| Saudi Arabia | GASTAT | National accounts, prices, labor, population, business, industry | Official statistics and dissemination policy; reuse restrictions apply |
| Saudi Arabia | Saudi Central Bank (SAMA) | Monetary, banking, credit, payments | Official page documents an API; API endpoint and terms are not tested |
| Saudi Arabia | Ministry of Investment / Invest Saudi | Investment registration and investor services | Official service page; eligibility is activity-specific |
| Saudi Arabia | HRSD | Labour law, employment, localization, occupational safety | Official legal/regulatory pages; amendments must be checked |
| Saudi Arabia | ZATCA | VAT, customs and tax regulations | Official VAT page; tax treatment needs project-specific review |
| Saudi Arabia | NCEC | Environmental permits and compliance | Official facility-permit page; classification is project-specific |

## Verification levels

- `catalogued`: a candidate source has been recorded but its landing page has not been independently checked.
- `landing_page_verified`: the official institutional landing or discovery page was located and reviewed.
- `api_documented_not_tested`: the institution documents an API, but the endpoint has not been called or tested.
- `access_tested`: a specific dataset endpoint or download was successfully accessed in a reproducible test.
- `ingested`: a specific dataset has been ingested and passed its data-quality checks.

These statuses must not be promoted without evidence. A working website does not establish that a specific dataset is accessible, current, suitable, or licensed for commercial reuse.

## Reuse and licensing: important restrictions

Every source remains `terms_review_required` unless a specific license or reuse permission has been checked and recorded. Public availability is not, by itself, permission for unrestricted commercial redistribution. An entry may use `open_license_verified` only when it includes an HTTPS `license_terms_url` pointing to the terms reviewed; that URL is metadata evidence, not an automated legal determination.

- **CAPMAS:** its Central Data Catalog distinguishes between data that are unavailable and licensed data files. Review the access status and conditions for each dataset; do not assume every catalog item is downloadable or reusable.
- **GASTAT:** its published dissemination policy states that entities wishing to publish official statistical data from surveys or administrative records need prior coordination and written permission/official email approval. Treat commercial redistribution or republishing as permission-required unless the relevant permission is documented.
- **SAMA:** the official portal summary describes an API and reusable formats, but the specific API, authentication, rate limits, and applicable terms still require direct testing and review.
- **Other authorities:** official legislation/service pages are discovery references, not blanket grants to republish page content or legal interpretations. Check current versions, attribution, copyright and reuse conditions.

Review copyright, terms of use, attribution, privacy, API limits, registration, and any written permission before ingestion or redistribution.

## Registry fields

Each entry records institution, country, official domain, landing page, optional data, policy and license-terms pages, topics, access methods, update-frequency information where known, endpoint status, license status, verification date, and a note explaining what was actually checked. A null update frequency means it has not been established at institution level. Frequencies may differ by dataset.

## Programmatic discovery and ingestion gate

Use `core.source_catalog.load_source_registry()` to load and validate the default registry. Use `find_sources(registry, country="EG", topic="prices")` for exact country/topic filtering and `get_source(registry, "sa_sama")` for stable-ID lookup.

`ingestion_readiness_report(registry)` explains why each source is or is not ready for ingestion. The gate validates the complete source record, then requires both a tested dataset endpoint (`access_tested` or `ingested`) and a verified open reuse license (`open_license_verified`) supported by an HTTPS `license_terms_url`. The seed sources are intentionally not ingestion-ready.

The catalog module performs no network requests and does not ingest data. A future connector must separately record the exact dataset, endpoint, access timestamp, response status, dataset publication/update date, schema, units, geography, license evidence, and quality checks. Do not mark an entire institution as ingested when only one dataset has passed those checks.

## Validation boundary

`core.source_registry.validate_source_registry` validates registry structure, HTTPS URLs against registered official domains, allowed status values, unique IDs, and date consistency. It does not independently verify the institution, fetch URLs, assess data quality, test access, or grant reuse rights. Those checks must be performed and logged separately.
