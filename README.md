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
- Optimistic, base and pessimistic scenarios / السيناريوهات المتفائلة والأساسية والمتحفظة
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
- Analyst-defined, probability-free downside stress scenarios for revenue, operating costs and replacement capex / اختبارات ضغط افتراضية بلا احتمالات محددة للإيرادات والتكاليف والإحلال الرأسمالي
- Evidence provenance, freshness and human-review gates for market, technical, operational and legal study sections / توثيق مصادر البيانات وحداثتها وبوابات مراجعة بشرية لأقسام السوق والفنية والتشغيلية والقانونية
- Transparent top-down and bottom-up TAM/SAM/SOM calculations with sourced/client-input/analyst-assumption classifications / حسابات واضحة لحجم السوق مع تمييز البيانات الموثقة ومدخلات العميل وافتراضات المحلل
- Study-quality PDF/Excel exports and strict JSON input validation / تقارير جودة الدراسة بصيغتي PDF وExcel والتحقق الصارم من مدخلات JSON
- Official-source discovery registry for Egypt and Saudi Arabia; registry entries are not live data connectors and reuse permissions remain subject to review / سجل استكشاف للمصادر الرسمية في مصر والسعودية، دون الادعاء بوجود موصلات بيانات حية أو تراخيص إعادة استخدام مؤكدة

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

The implemented formulas, cash-flow conventions, IRR limitations, tax assumptions, numeric safety boundaries, and loan-model limitations are documented in [Financial Model Assumptions](docs/FINANCIAL_MODEL_ASSUMPTIONS.md). See the [Architecture Guide](docs/ARCHITECTURE.md) for module responsibilities and security boundaries, the [Project JSON Schema](docs/PROJECT_SCHEMA.md) for import/export fields and validation ranges, and the [Streamlit Cloud Deployment Guide](docs/STREAMLIT_DEPLOYMENT.md) for runtime and hosted QA requirements.

## Project structure | هيكل المشروع

```text
.
├── app.py
├── core/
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
├── docs/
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

Project profiles are portable JSON files stored by the user; they are not cloud-synced or stored in a permanent multi-user database. The starter model assumes constant annual operating profit. The separate advanced model supports annual operating taxes, straight-line depreciation, working capital, independently configurable revenue and operating-cost growth, salvage proceeds, annual replacement-capex outflows, and a separate loan amortization schedule. Advanced simple payback is calculated from cumulative undiscounted project cash flows and interpolated within the recovery year; it is not discounted payback. Tax-loss carryforwards, jurisdiction-specific tax rules, inflation, price escalation, and the depreciation tax shield for replacement assets are not modeled. Replacement-capex amounts are user-entered cash outflows only.

The PDF export uses an available system DejaVu Sans font for Arabic when present; Arabic glyph shaping and rendering can depend on the deployment environment. The Excel export escapes formula-like untrusted text cells, but exported workbooks should still be reviewed before being shared with third parties. Break-even is calculated from a separate set of fixed-cost and per-unit assumptions; users should ensure those assumptions are consistent with their operating model.

All outputs are estimates based on user-provided assumptions. Have the model and inputs reviewed by qualified professionals before relying on them for investment or financing decisions.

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
- [ ] Sector-specific templates and independently researched sample datasets
- [ ] Visual QA of PDF rendering on the hosted deployment
- [x] Evidence provenance and study-completeness review foundation (human approval remains mandatory)
- [x] TAM/SAM/SOM input-based calculation with explicit source lineage
- [x] Probability-free stress scenarios and replacement-capex cash-flow inputs

## Contributing | المساهمة

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md), open an issue for substantial changes, and include tests for changes to financial calculations.

## License

Released under the MIT License. See [LICENSE](LICENSE).


### Project financing metrics

The `core.financing_model` module provides annual loan amortization, project IRR/NPV, equity IRR, debt service, and minimum/average DSCR. Supply unlevered project cash flows and explicit operating `cfads_cash_flows` for DSCR. The application excludes terminal salvage proceeds and final working-capital release from its CFADS proxy. For backward compatibility, omitting explicit CFADS uses a legacy project-cash-flow proxy that may include terminal proceeds; its `dscr_basis` is labeled `project_cash_flows_legacy` and must not be treated as lender-ready without independent reconciliation. Lender-specific CFADS definitions still require review. The initial version models level-payment debt only; fees, grace periods, balloon payments, refinancing, and tax recalculation are not inferred.

 
### Multi-crop project files and reports

Multi-crop assumptions are included in version 2 project JSON exports and restored with their crop-level inputs. Version 1 project files remain importable. The multi-crop tab provides dedicated PDF and Excel exports with consolidated farm metrics and crop-level schedules.


## Evidence quality and country review gates

The project includes a provenance validation layer (core/evidence_quality.py) and official-source discovery metadata (data/source_registry.json). These tools do not fetch or certify data. Dataset-level access, methodology, freshness, and reuse terms must be checked by an analyst. Egypt and Saudi tax profiles are deliberately not pre-populated with statutory rates; they require a dated, sourced, human-reviewed profile. See docs/EVIDENCE_QUALITY_AND_COUNTRY_REVIEW.md.


Additional reliability modules: core/evidence.py, core/evidence_quality.py, core/study_sections.py, core/market_sizing.py, and core/risk_analysis.py. See docs/EVIDENCE_QUALITY_AND_COUNTRY_REVIEW.md and docs/MARKET_SIZING_AND_COMMERCIAL_READINESS.md for limits and review gates.


Validation and release acceptance criteria are documented in docs/VALIDATION_AND_LAUNCH_PLAN.md. Passing unit tests alone is not a production release gate.
