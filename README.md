# Arabic Feasibility AI

[![Tests](https://github.com/asnd79/arabic-feasibility-ai/actions/workflows/tests.yml/badge.svg)](https://github.com/asnd79/arabic-feasibility-ai/actions/workflows/tests.yml)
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
- Revenue-cost sensitivity analysis / تحليل حساسية الإيرادات والتكاليف
- Arabic and English interface / واجهة عربية وإنجليزية
- Advanced annual project cash flows with depreciation, operating tax, working capital, revenue growth and a separate loan schedule / نموذج مالي متقدم للإهلاك والضرائب ورأس المال العامل ونمو الإيرادات وجدول قرض مستقل
- Downloadable PDF summary and Excel workbook / تنزيل تقرير PDF وملف Excel
- Versioned JSON project profiles with validated import and export / حفظ واستعادة ملفات المشاريع بصيغة JSON مع التحقق من سلامة البيانات

## Run locally | التشغيل محلياً

Requires Python 3.10 or newer.

```bash
git clone https://github.com/asnd79/arabic-feasibility-ai.git
cd arabic-feasibility-ai

python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

## Example project | نموذج تجريبي

A fictional factory profile is available in [examples/egypt_small_factory_sample.json](examples/egypt_small_factory_sample.json). See [examples/README.md](examples/README.md) for import instructions and the important note that all sample figures are illustrative, not market data.

## Run tests | تشغيل الاختبارات

The project uses Python's built-in unittest framework:

```bash
python -m unittest discover -s tests -v
```

Tests also run automatically on pushes and pull requests through GitHub Actions.

## Financial model reference | مرجع النموذج المالي\n\nThe implemented formulas, cash-flow conventions, IRR limitations, tax assumptions, and loan-model boundaries are documented in [Financial Model Assumptions](docs/FINANCIAL_MODEL_ASSUMPTIONS.md).\n\n## Project structure | هيكل المشروع

```text
.
├── app.py
├── core/
│   ├── advanced_model.py
│   ├── financial_engine.py
│   ├── project_io.py
│   ├── reporting.py
│   ├── scenarios.py
│   └── sensitivity.py
├── tests/
│   ├── test_advanced_model.py
│   ├── test_financial_engine.py
│   ├── test_project_io.py
│   └── test_reporting.py
├── .github/
│   ├── ISSUE_TEMPLATE/
│   │   └── bug_report.md
│   └── workflows/
│       └── tests.yml
├── CHANGELOG.md
├── CODE_OF_CONDUCT.md
├── CONTRIBUTING.md
├── LICENSE
├── README.md
├── requirements.txt
└── SECURITY.md
```

## Important limitations | حدود الاستخدام

This project is an early-stage educational and analytical tool. It is **not** a complete professional feasibility-study system and does not provide investment, legal, tax, or accounting advice.

Project profiles are portable JSON files stored by the user; they are not cloud-synced or stored in a permanent multi-user database. The starter model assumes constant annual operating profit. The separate advanced model supports annual operating taxes, straight-line depreciation, working capital, revenue growth, salvage proceeds, and a separate loan amortization schedule. Advanced simple payback is calculated from cumulative undiscounted project cash flows and interpolated within the recovery year; it is not discounted payback. Tax-loss carryforwards, jurisdiction-specific tax rules, inflation, price escalation, and replacement capex are not yet modeled. The PDF export uses an available system DejaVu Sans font for Arabic when present; PDF Arabic glyph rendering can depend on the deployment environment. Break-even is calculated from a separate set of fixed-cost and per-unit assumptions; users should ensure those assumptions are consistent with their operating model.

All outputs are estimates based on user-provided assumptions. Have the model and inputs reviewed by qualified professionals before relying on them for investment or financing decisions.

## Roadmap

- [x] Bilingual Streamlit starter
- [x] Financial calculation engine
- [x] Unit tests for core financial formulas
- [x] Cash-flow, break-even, scenarios and sensitivity views
- [x] Automated test workflow
- [x] Downloadable PDF and Excel reports
- [x] Versioned JSON project import/export with allow-listed fields and validation
- [ ] Persistent multi-user project storage
- [ ] More detailed monthly and annual financial model
- [x] Contributor, security, and community-governance documentation
- [x] Structured bug-report template
- [x] Automated tests for the advanced financial model
- [ ] Sector-specific templates and sample datasets

## Contributing | المساهمة

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md), open an issue for substantial changes, and include tests for changes to financial calculations.

## License

Released under the MIT License. See [LICENSE](LICENSE).
