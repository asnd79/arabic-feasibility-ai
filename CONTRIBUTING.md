# Contributing

Thank you for considering a contribution to Arabic Feasibility AI.

## Before you start

- Use Python 3.11 or newer.
- Check existing issues and open a new issue before making large or breaking changes.
- Keep the application bilingual where practical (Arabic and English).
- Keep financial formulas in the `core/` package rather than embedding them in the Streamlit interface.
- Explain assumptions, units, timing conventions, and limitations for every new financial metric.
- Never include customer data, confidential financial assumptions, credentials, or secrets in source control.

## Development setup

1. Fork the repository and create a focused branch.
2. Create and activate a virtual environment.
3. Install development and runtime dependencies with `pip install -r requirements-dev.txt`.
4. Run the full test suite with `python -m unittest discover -s tests -v`.
5. Run the core branch-coverage check:
   ```bash
   coverage run --branch --source=core -m unittest discover -s tests -v
   coverage report -m --fail-under=85
   ```
6. Audit runtime dependencies with `pip-audit -r requirements-dev.txt --progress-spinner off`.
7. Open a pull request using the repository's pull-request template.

The GitHub Actions workflow runs the tests, coverage gate, dependency audit, and CodeQL analysis automatically on supported Python versions.

## Financial correctness

- State the formula, timing convention, and whether cash flows are project, debt, or equity cash flows.
- Avoid silently changing existing metric definitions.
- Add independently calculated reference cases for every changed financial formula.
- Handle invalid, missing, non-finite, and out-of-range inputs explicitly.
- Keep unlevered project cash flows separate from debt amortization unless implementing a clearly defined equity cash-flow model.
- Do not present estimates as guaranteed returns or professional advice.
- Update `docs/FINANCIAL_MODEL_ASSUMPTIONS.md` and relevant schema documentation when formulas or assumptions change.

## UI and reporting

- Keep Arabic and English views consistent.
- Include screenshots for meaningful UI changes where practical.
- For report changes, test PDF and Excel generation and check formula-injection safety.
- Do not claim hosted visual QA is complete until the deployed report has been inspected.

## Code of conduct

Be respectful, constructive, and welcoming. Harassment, discrimination, and abusive behavior are not acceptable.
