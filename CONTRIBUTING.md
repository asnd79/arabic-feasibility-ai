# Contributing

Thank you for considering a contribution to Arabic Feasibility AI.

## Before you start

- Check existing issues and open a new issue before making large or breaking changes.
- Keep the application bilingual where practical (Arabic and English).
- Keep financial formulas in the `core/` package rather than embedding them in the Streamlit interface.
- Explain assumptions and limitations for every new financial metric.

## Development

1. Fork the repository and create a focused branch.
2. Install dependencies with `pip install -r requirements.txt`.
3. Run tests with `python -m unittest discover -s tests -v`.
4. Add or update tests whenever financial calculations change.
5. Open a pull request with a clear summary, rationale, and screenshots for UI changes where useful.

## Financial correctness

- State the formula and timing convention used.
- Avoid silently changing existing metric definitions.
- Handle invalid or missing inputs explicitly.
- Do not present estimates as guaranteed returns or professional advice.

## Code of conduct

Be respectful, constructive, and welcoming. Harassment, discrimination, and abusive behavior are not acceptable.
