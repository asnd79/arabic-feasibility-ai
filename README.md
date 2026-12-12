# Arabic Feasibility AI

[![Tests](https://github.com/asnd79/arabic-feasibility-ai/actions/workflows/tests.yml/badge.svg)](https://github.com/asnd79/arabic-feasibility-ai/actions/workflows/tests.yml)
[![CodeQL](https://github.com/asnd79/arabic-feasibility-ai/actions/workflows/codeql.yml/badge.svg)](https://github.com/asnd79/arabic-feasibility-ai/actions/workflows/codeql.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**An open-source, bilingual starter toolkit for early-stage feasibility analysis.**  
**أداة مفتوحة المصدر ثنائية اللغة للتحليل المالي الأولي ودراسات الجدوى.**

Live demo: https://arabic-feasibility-ai.streamlit.app/

## What it does | الوظائف

- Monthly and annual operating profit / الربح التشغيلي الشهري والسنوي
- ROI, NPV, IRR and simple payback interpolated from cumulative cash flows / العائد على الاستثمار وصافي القيمة الحالية ومعدل العائد الداخلي وفترة الاسترداد البسيطة المحسوبة من التدفقات التراكمية
- Annual cash-flow schedule and cumulative cash flow / جدول التدفقات النقدية والتدفق التراكمي
- Break-even units using fixed cost, selling price and variable cost / نقطة التعادل بناءً على التكاليف الثابتة وسعر البيع والتكلفة المتغيرة
- Optimistic, base and pessimistic scenarios plus an interactive bilingual probability-weighted risk panel for expected NPV, downside probability, and NPV dispersion / السيناريوهات المتفائلة والأساسية والمتحفظة، مع لوحة تفاعلية ثنائية اللغة لتحليل NPV المرجح بالاحتمالات واحتمال الخسارة وتشتت النتائج
- Monthly profit sensitivity and advanced project NPV sensitivity matrix for revenue and operating-cost shocks / تحليل حساسية الربح الشهري ومصفوفة حساسية NPV المتقدمة لتغير الإيرادات وتكاليف التشغيل
- Arabic and English interface / واجهة عربية وإنجليزية
- Advanced annual project cash flows with depreciation, operating tax, working capital, separate revenue and operating-cost growth assumptions, and a separate loan schedule / نموذج مالي متقدم للإهلاك والضرائب ورأس المال العامل وافتراضات مستقلة لنمو الإيرادات وتكاليف التشغيل وجدول قرض مستقل
- Project versus equity IRR, annual debt-service schedule, and DSCR analysis integrated into the bilingual app and downloadable reports / فصل عائد المشروع عن عائد المستثمر مع جدول خدمة الدين وتحليل DSCR ضمن الواجهة والتقارير
- Monthly project cash-flow model with custom monthly revenue/cost schedules, explicit month-0 funding, terminal working-capital release, and either revenue-percentage or receivables/inventory/payables operating-cycle working capital / نموذج تدفقات نقدية شهرية بجداول إيرادات وتكاليف موسمية، وتمويل الشهر صفر وتحرير رأس المال العامل وطريقتين لتقديره: نسبة الإيرادات أو دورة العملاء والمخزون والموردين
- Single-crop and multi-crop agriculture operating models with crop-level production/costs, shared farm fixed costs, land-use validation, contribution margin, and farm-level break-even revenue / نماذج زراعية لمحصول واحد وعدة محاصيل مع حساب إنتاج وتكاليف كل محصول والتكاليف الثابتة المشتركة والتحقق من المساحة وهامش المساهمة وإيراد التعادل للمزرعة
- Downloadable PDF summary and Excel workbook / تنزيل تقرير PDF وملف Excel
- Spreadsheet formula-injection protection for exported text cells / حماية النصوص المصدّرة إلى Excel من التفسير كمعادلات
- Versioned JSON project profiles with validated import and export / حفظ واستعادة ملفات المشاريع بصيغة JSON مع التحقق من سلامة البيانات
- Numeric range and overflow checks in financial calculations / التحقق من النطاقات العددية ومنع نتائج الفائض الحسابي
- Evidence provenance and a curated Egypt/Saudi official-source registry with ingestion-readiness gates / توثيق الأدلة وسجل مصادر رسمية لمصر والسعودية وبوابات جاهزية استيراد البيانات
- Explainable decision-readiness checklist with evidence freshness/coverage and explicit human-review boundaries / قائمة تحقق تفسيرية لجاهزية القرار مع تغطية الأدلة وحداثتها وحدود واضحة للمراجعة البشرية
- Client PDF/Excel exports include probability-weighted scenario results, decision-readiness disclosures, and a bounded evidence/source register with provenance and reuse-license status / تقارير PDF وExcel للعملاء تتضمن نتائج تحليل المخاطر وإفصاحات الجاهزية وسجل أدلة ومصادر موثقاً ومحدود الحجم مع حالة إعادة الاستخدام
- Published fictional customer-journey evaluation, calculated results, release caveats and current prototype score / توثيق تجربة عميل افتراضي ونتائج الحساب والتقييم الحالي وحدود جاهزية الإصدار

## Run locally | التشغيل محلياً

Requires Python 3.11 or newer. The automated test matrix currently covers Python 3.11, 3.12 and 3.13.

```bash
git clone https://github.com/asnd79/arabic-feasibility-ai.git
cd arabic-feasibility-ai

python -m venv .venv
# Windows PowerShell:
.venv/Scripts/Activate.ps1
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

## Example project | نموذج تجريبي

Fictional importable profiles are available for an Egyptian factory, Egyptian agriculture project, and Saudi services business. See [examples/README.md](examples/README.md) for the profile list and import instructions.

**Important:** every amount, cost, tax rate, growth rate, and loan assumption in these samples is illustrative only. These are not verified market research, bank offers, tax advice, or bankable feasibility studies. Replace all sample inputs with researched project data before making decisions.

## Run tests | تشغيل الاختبارات

The project uses Python's built-in `unittest` framework:

```bash
python -m unittest discover -s tests -v
```

Tests also run automatically on pushes and pull requests through GitHub Actions. The CI workflow measures branch coverage for the `core/` package and enforces a minimum 85% coverage threshold. It also audits runtime and development dependencies for known vulnerabilities with `pip-audit`. To run the same coverage report locally, install the development dependencies with `pip install -r requirements-dev.txt`, then run `coverage run --branch --source=core -m unittest discover -s tests -v` followed by `coverage report -m`.

## Financial model reference | مرجع النموذج المالي

The implemented formulas, cash-flow conventions, IRR limitations, tax assumptions, numeric safety boundaries, and loan-model limitations are documented in [Financial Model Assumptions](docs/FINANCIAL_MODEL_ASSUMPTIONS.md). See the [Customer Journey Evaluation](docs/CUSTOMER_JOURNEY_EVALUATION.md) for a fictional end-to-end test and honest prototype-readiness assessment. See the [Architecture Guide](docs/ARCHITECTURE.md) for module responsibilities and security boundaries, the [Project JSON Schema](docs/PROJECT_SCHEMA.md) for import/export fields and validation ranges, and the [Streamlit Cloud Deployment Guide](docs/STREAMLIT_DEPLOYMENT.md) for runtime and hosted QA requirements.

## Project structure | هيكل المشروع

```text
.
├── app.py
├── core/
│   ├── evidence.py
│   ├── decision_readiness.py
│   ├── source_registry.py
│   ├── source_catalog.py
│   ├── advanced_model.py
│   ├── agriculture_model.py
│   ├── financing_model.py
│   ├── financial_engine.py
│   ├── manufacturing_model.py
│   ├── monthly_cash_flow.py
│   ├── multi_crop_agriculture.py
│   ├── project_io.py
│   ├── reporting.py
│   ├── scenarios.py
│   └── sensitivity.py
├── data/
│   └── source_registry.json
├── docs/
│   ├── SOURCE_REGISTRY.md
│   ├── EVIDENCE_PROVENANCE.md
│   ├── DECISION_READINESS.md
│   ├── ARCHITECTURE.md
│   ├── CLAUDE_OSS_READINESS.md
│   ├── FINANCIAL_MODEL_ASSUMPTIONS.md
│   ├── PROJECT_SCHEMA.md
│   └── STREAMLIT_DEPLOYMENT.md
├── examples/
│   ├── README.md
│   ├── egypt_agriculture_sample.json
│   ├── egypt_small_factory_sample.json
│   └── saudi_services_sample.json
├── tests/
│   ├── test_evidence.py
│   ├── test_decision_readiness.py
│   ├── test_customer_journey.py
│   ├── test_source_registry.py
│   ├── test_source_catalog.py
│   ├── test_advanced_model.py
│   ├── test_financing_model.py
│   ├── test_manufacturing_model.py
│   ├── test_monthly_cash_flow.py
│   ├── test_multi_crop_agriculture.py
│   ├── test_app_smoke.py
│   ├── test_financial_engine.py
│   ├── test_project_io.py
│   ├── test_reporting.py
│   └── test_scenarios.py
├── .github/
│   ├── dependabot.yml
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.md
│   │   └── feature_request.md
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── workflows/
│       ├── codeql.yml
│       └── tests.yml
├── .coveragerc
├── CHANGELOG.md
├── CODE_OF_CONDUCT.md
├── CONTRIBUTING.md
├── LICENSE
├── README.md
├── packages.txt
├── requirements.txt
├── requirements-dev.txt
└── SECURITY.md
```

## Important limitations | حدود الاستخدام

This project is an early-stage educational and analytical tool. It is **not** a complete professional feasibility-study system and does not provide investment, legal, tax, or accounting advice.

Project profiles are portable JSON files stored by the user; they are not cloud-synced or stored in a permanent multi-user database. The starter model assumes constant annual operating profit. The separate advanced model supports annual operating taxes, straight-line depreciation, working capital, independently configurable revenue and operating-cost growth, salvage proceeds, and a separate loan amortization schedule. Advanced simple payback is calculated from cumulative undiscounted project cash flows and interpolated within the recovery year; it is not discounted payback. Tax-loss carryforwards, jurisdiction-specific tax rules, inflation, price escalation, and replacement capex are not yet modeled.

Arabic PDF export requires an installed Unicode Arabic-capable font (DejaVu Sans is installed on Streamlit Community Cloud through `packages.txt`) and the `arabic-reshaper` / `python-bidi` runtime dependencies. If the font or shaping pipeline is unavailable, PDF generation now fails with an actionable error instead of silently producing incorrectly shaped Arabic. In the advanced report panel, PDF and Excel exports are isolated so a PDF failure does not suppress the Excel download. Hosted visual QA is still required. The Excel export escapes formula-like untrusted text cells, but exported workbooks should still be reviewed before being shared with third parties. Break-even is calculated from a separate set of fixed-cost and per-unit assumptions; users should ensure those assumptions are consistent with their operating model.

The initial official-source registry is metadata only and does not import live datasets. Dataset-level access and commercial reuse rights must be checked before ingestion; see [Official Source Registry](docs/SOURCE_REGISTRY.md) and [Evidence Provenance](docs/EVIDENCE_PROVENANCE.md).

All outputs are estimates based on user-provided assumptions. Have the model and inputs reviewed by qualified professionals before relying on them for investment or financing decisions.

### Customer report delivery

Advanced PDF reports include a branded preliminary cover, issue timestamp, document status/version, confidentiality labeling, page numbering, and clickable validated HTTP(S) source links. Excel evidence registers also preserve validated source URLs as clickable hyperlinks. Reports include a financial-indicator interpretation register for NPV, IRR, simple payback, and DSCR, plus explicit model limitations. Evidence provenance and user assumptions are exported in separate registers so entered assumptions are not presented as verified facts.

Excel workbooks include a document metadata sheet, financial summary, cash-flow and loan schedules, and any additional evidence, assumption, risk, readiness, financing, and sector tables used in the report. Arabic and English exports use localized worksheet labels and reading direction.

The cover and document status identify the output as preliminary; they do not certify market research, regulatory compliance, bankability, or investment suitability. The standard advanced export separates calculated financial indicators from user-entered assumptions. Its manufacturing economics worksheet is explicitly standalone and is not automatically reconciled into the core project NPV. Source registration is not a substitute for verifying the source's accuracy or commercial reuse rights. PDF visual QA on the hosted deployment remains outstanding.

## Roadmap

- [x] Bilingual Streamlit starter
- [x] Financial calculation engine
- [x] Unit tests for core financial formulas
- [x] Cash-flow, break-even, scenarios and sensitivity views
- [x] Automated test workflow across supported Python versions
- [x] Downloadable PDF and Excel reports
- [x] Versioned JSON project import/export with allow-listed fields and validation
- [x] Contributor, security, and community-governance documentation
- [x] Structured bug-report template
- [x] Automated tests for the advanced financial model and bilingual app startup
- [x] Illustrative importable project profile
- [ ] Persistent multi-user project storage
- [x] Monthly project cash-flow model with explicit working-capital timing and operating-cycle assumptions
- [ ] More detailed integrated monthly and annual financial model
- [ ] Sector-specific templates and researched sample datasets
- [x] Evidence provenance validation and official-source registry seed
- [x] Source discovery helpers and ingestion eligibility gates
- [ ] Dataset-level connectors with tested access, licensing, freshness and quality checks
- [ ] Visual QA of PDF rendering on the hosted deployment

## Contributing | المساهمة

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md), open an issue for substantial changes, and include tests for changes to financial calculations.

## License

Released under the MIT License. See [LICENSE](LICENSE).


### Project financing metrics

The `core.financing_model` module provides annual loan amortization, project IRR/NPV, equity IRR, debt service, minimum DSCR, arithmetic-average annual DSCR (`average_dscr`), and period aggregate DSCR (`aggregate_dscr` = total CFADS / total debt service). The bilingual financing view and exported report summary label both definitions explicitly. Under the current level-payment loan schedule these two aggregate measures coincide, but the distinction is retained for future variable-payment schedules. Supply unlevered project cash flows and explicit operating `cfads_cash_flows` for DSCR. The application excludes terminal salvage proceeds and final working-capital release from its CFADS proxy. For backward compatibility, omitting explicit CFADS uses a legacy project-cash-flow proxy that may include terminal proceeds; its `dscr_basis` is labeled `project_cash_flows_legacy` and must not be treated as lender-ready without independent reconciliation. Lender-specific CFADS definitions still require review. The initial version models level-payment debt only; fees, grace periods, balloon payments, refinancing, and tax recalculation are not inferred.

 
### Multi-crop project files and reports

Multi-crop assumptions are included in version 2 project JSON exports and restored with their crop-level inputs. Version 1 project files remain importable. The multi-crop tab provides dedicated PDF and Excel exports with consolidated farm metrics and crop-level schedules.
