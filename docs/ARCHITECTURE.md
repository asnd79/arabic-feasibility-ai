# Architecture guide

This guide describes the current application structure and trust boundaries. It is intended for contributors and maintainers; it does not imply that the application is a complete enterprise feasibility platform.

## High-level flow

```mermaid
flowchart TD
    A[Streamlit UI: app.py] --> B[Validated user inputs]
    B --> C[Core financial engine]
    B --> D[Advanced project model]
    B --> E[Scenario and sensitivity modules]
    A --> F[Project JSON import/export]
    C --> G[Calculated indicators]
    D --> G
    E --> G
    G --> H[PDF and Excel reporting]
    F --> A
```

## Responsibilities

- `app.py`: Streamlit shell: page setup, language selector, project import/export, sidebar inputs, headline metrics, and tab dispatch. Keep financial formulas out of this file.
- `app_ui/`: one renderer module per tab (`cash_flow_tab`, `break_even_tab`, `scenarios_tab`, `sensitivity_tab`, `advanced_model_tab`, `monthly_cash_flow_tab`, `agriculture_tab`, `manufacturing_tab`, `multi_crop_tab`). Each exposes `render_<name>_tab(ctx)`, reads the shell values it needs from the shared `UiContext` (`app_ui/context.py`), and contains bilingual labels, widget state, and user-facing validation messages only. Financial formulas stay in `core/`.
- `core/financing_model.py`: annual loan amortization, project-versus-equity cash flows, DSCR, and financing metrics; assumes level-payment debt and caller-supplied CFADS.
- `core/financial_engine.py`: starter operating model, cash-flow construction, NPV, IRR, ROI, payback, and break-even calculations.
- `core/advanced_model.py`: annual unlevered project cash flows, straight-line depreciation, and a separate annual loan amortization schedule.
- `core/monthly_cash_flow.py`: monthly unlevered cash flows with explicit month-0 investment and working-capital funding/release conventions.
- `core/agriculture_model.py`: assumption-driven single-crop production, revenue, cost, operating-profit, and break-even calculations.
- `core/multi_crop_agriculture.py`: consolidated multi-crop farm economics with per-crop assumptions, shared fixed costs, physical land-use checks, contribution margin, and farm-level break-even revenue.
- `core/manufacturing_model.py`: annual manufacturing capacity, unit contribution, operating profit, break-even utilization, and margin-of-safety calculations.
- `core/scenarios.py`: optimistic/base/pessimistic operating scenarios built on the shared financial engine.
- `core/sensitivity.py`: revenue/cost sensitivity matrix built on the shared financial engine.
- `core/project_io.py`: bounded, versioned, allow-listed JSON profile import/export. Unknown fields, duplicate keys, unsupported schema versions, invalid numeric inputs, and deeply nested malformed documents are rejected.
- `core/reporting.py`: PDF and XLSX report generation, including optional sector-specific and monthly schedules. Excel text cells are escaped to prevent formula-like user input from being executed as spreadsheet formulas.
- `tests/`: deterministic unit, reference-case, import/export, report-generation, and Streamlit smoke tests.

## Financial-model boundaries

The starter, annual advanced, monthly, and sector-specific models are intentionally separate:

1. The starter model estimates operating profit from constant monthly revenue and costs.
2. The advanced model creates annual project cash flows before financing (unlevered basis).
3. The loan amortization schedule is displayed separately from unlevered project cash flows.
4. `core/financing_model.py` combines the unlevered project cash flows with loan proceeds and debt service to calculate equity cash flows and equity IRR. DSCR uses the supplied project cash flow as a CFADS proxy; the user must confirm that this cash flow is appropriate for the lender's DSCR definition.
4. The advanced tax model does not implement country-specific tax rules or tax-loss carryforwards.
5. Working capital is modeled as a percentage of revenue and released at the end of the project.
6. The break-even calculation uses a separate set of fixed-cost and per-unit assumptions; users must reconcile those with the operating model.
7. The monthly model accepts explicit monthly revenue and cost series and a simplified working-capital percentage; it excludes tax, debt, depreciation, and seasonality.
8. The single-crop and multi-crop agriculture models are annual operating models; they are not complete farm capex, agronomy, tax, financing, or irrigation models.

See [FINANCIAL_MODEL_ASSUMPTIONS.md](FINANCIAL_MODEL_ASSUMPTIONS.md) for formulas, timing conventions, and known limitations.

## Data and security boundaries

- Project profiles are processed in memory and downloaded/uploaded by the user as JSON files. The current application does not provide user accounts, a server-side customer database, or cloud synchronization.
- Imported project files are limited in size and mapped to an explicit field allow-list.
- Do not add secrets, API keys, real customer information, or confidential financial assumptions to source control, sample files, screenshots, issues, or pull requests.
- Treat all sample project values as fictional demonstration data.
- Do not pass untrusted text into spreadsheet cells without applying the reporting module's formula-injection protection.

## Change workflow

1. Open an issue for substantial feature or model changes.
2. Keep each pull request focused and based on the current `main` branch.
3. Add an independent reference case for every changed financial formula.
4. Run `python -m unittest discover -s tests -v`.
5. Confirm the GitHub Actions matrix passes on all supported Python versions.
6. Update the formula reference and limitations when assumptions or definitions change.
7. For UI changes, inspect both Arabic and English views and include screenshots where practical.

## Planned architectural evolution

Potential future work includes a reusable service layer independent of Streamlit, seasonal agriculture schedules and agronomic constraints, sector-specific modules for trade, exports and services, and optional persistent storage. These should be introduced incrementally with migration plans.
