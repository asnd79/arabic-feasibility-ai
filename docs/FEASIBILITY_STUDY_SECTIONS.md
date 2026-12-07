# Evidence-linked feasibility study sections

## Purpose

The application now provides structured spaces for four substantive workstreams: market, technical, operational, and legal/regulatory. Each workstream contains six required topics. Narrative is entered by the project analyst; the application does not invent market size, prices, competitor shares, equipment specifications, staffing levels, permits, or legal conclusions.

## Evidence model

Every material factual claim should be recorded as an evidence item in the Decision readiness tab and linked to its record ID at the relevant study topic. Only `verified_observation` and `source_estimate` records count as sourced links. Client inputs, assumptions, and AI interpretations remain distinguishable and do not satisfy sourced-evidence coverage.

A linked source must still be reviewed by a person for:
- Whether the document actually supports the specific claim.
- Publisher authority, methodology, sample, geography, units, and period.
- Publication date, update schedule, and comparability.
- License and commercial reuse rights.
- Conflicts with other sources and project-specific context.

The system flags stale records and invalid/non-sourced record IDs. Only current sourced links count toward section evidence coverage; stale links remain visible but do not satisfy current-source coverage. A fully linked section is labeled **evidence-linked — human review required**, never approved or legally compliant.

## Section coverage

| Section | Required topics |
|---|---|
| Market | Customer segments; demand and estimation basis; competitors and positioning; pricing; sales/distribution channels; trends and seasonality |
| Technical | Site and capacity; process/technology; machinery; utilities; inputs/suppliers; quality and safety requirements |
| Operational | Organization; staffing; procurement/inventory; operating plan; maintenance/continuity; logistics/customer service |
| Legal/regulatory | Legal form/ownership; licenses/permits; land/building rights; environment/HSE; labor/social insurance/tax; contracts/IP/data protection |

## Official source discovery directory

The curated directory is a discovery aid, not a data connector or legal opinion. The seed currently lists official institutions and entry pages for Egypt and Saudi Arabia. The directory records landing-page status and reuse-term review status separately; it does not claim that individual datasets were downloaded or that reuse is permitted.

Examples of official entry points:
- Egypt market statistics: CAPMAS.
- Egypt investment incorporation and licensing: GAFI.
- Egypt industrial licensing and legislation: Industrial Development Authority.
- Egypt labor legislation: Ministry of Labour.
- Egypt tax legislation and guidance: Egyptian Tax Authority (ETA).
- Saudi statistics and economic indicators: GASTAT.
- Saudi investment registration: Ministry of Investment / Invest Saudi.
- Saudi labor legislation: HRSD.
- Saudi tax guidance: ZATCA.
- Saudi monetary and banking indicators: SAMA.

## Workflow

1. Select the project country.
2. Use the suggested official-source directory to discover candidate publishers and legislation.
3. Retrieve the actual publication, dataset, law, standard, or permit requirement relevant to the project.
4. Create a sourced evidence record with the exact claim, value, unit, geography, publication date, retrieval time, methodology, and reuse status. When the item comes from the curated directory, retain its source registry ID as well as the actual dataset/publication URL.
5. Link that evidence record ID to the individual study topic it supports.
6. Enter project-specific analysis and explicitly state unavailable information.
7. Review stale links, missing evidence, and unresolved legal/technical questions with qualified specialists.
8. Export the section status and claim-level source register with the financial report.

## Important boundaries

- Source registry links are not live data feeds. Automated ingestion, endpoint testing, licensing verification, and dataset quality checks remain future work.
- A URL link is traceability metadata, not proof that the cited material supports the claim.
- Legal applicability depends on project activity, location, investor profile, facility risk class, and the regulations in force at the report date. The tool does not provide legal advice.
- Technical suitability, capacity, process safety, environmental impact, and engineering compliance require project documents and qualified engineering review.
- Market sizing must state its method (top-down, bottom-up, or demand survey), period, geography, assumptions, and uncertainty. The application does not calculate a market size from unverified inputs.
- No section should be described as complete merely because text has been entered or a URL has been linked.
