# Official source registry

The machine-readable seed is `data/source_registry.json`. It records official discovery points for Egypt and Saudi Arabia. It is a source catalogue, not a dataset and not a live-data integration.

## Verification levels

- `catalogued`: a candidate source has been recorded but its landing page has not been independently checked.
- `landing_page_verified`: the official institutional landing page was located and reviewed.
- `api_documented_not_tested`: the institution documents an API, but the endpoint has not been called or tested.
- `access_tested`: a specific endpoint or download was successfully accessed in a reproducible test.
- `ingested`: a specific dataset has been ingested and passed its data-quality checks.

These statuses must not be promoted without evidence. A working website does not establish that a specific dataset is accessible or suitable.

## Reuse and licensing

Every source begins with `terms_review_required` unless a specific license or reuse permission has been checked and recorded. Public availability is not, by itself, permission for unrestricted commercial redistribution. Review copyright, terms of use, attribution, privacy, API limits, and any registration requirements before ingestion or redistribution.

## Registry fields

Each entry records its institution, country, official domain, landing page, optional data and policy pages, topics, access methods, update-frequency information where known, endpoint status, license status, verification date, and a note explaining what was actually checked.

A null update frequency means it has not been established at registry level. Frequencies may differ by dataset, even within one institution.

## Current seed limitations

The initial catalogue covers CAPMAS and the Ministry of Planning, Economic Development and International Cooperation in Egypt, and GASTAT and SAMA in Saudi Arabia. It does not contain market values, price series, tax rates, forecasts, or fabricated API endpoints. SAMA's official information page documents an API service, but the endpoint and access conditions remain untested.

## Validation

Use `core.source_registry.validate_source_registry` to validate registry structure before downstream use. Structural validation checks HTTPS URLs against the registered official domain (including legitimate subdomains). It does not independently verify the institution, fetch URLs, assess data quality, test access, or grant reuse rights. Those checks must be performed and logged separately.


## Programmatic discovery and ingestion gate

Use `core.source_catalog.load_source_registry()` to load and validate the default registry. Pass a filesystem path to load another registry. Use `find_sources(registry, country="EG", topic="prices")` for exact country/topic filtering and `get_source(registry, "sa_sama")` for stable-ID lookup.

`ingestion_readiness_report(registry)` explains why each source is or is not ready for ingestion. The gate requires both a tested dataset endpoint (`access_tested` or `ingested`) and a verified open reuse license (`open_license_verified`). The four seed sources are intentionally not ingestion-ready yet.

The catalog module performs no network requests and does not ingest data. A future connector must separately record the exact dataset, endpoint, access timestamp, response status, dataset publication/update date, schema, units, geography, license evidence, and quality checks. Do not mark an entire institution as ingested when only one dataset has passed those checks.
