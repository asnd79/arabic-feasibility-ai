# Streamlit Community Cloud deployment guide

This project is deployed at:

https://arabic-feasibility-ai.streamlit.app/

The app entry point is `app.py`, runtime Python dependencies are declared in the repository-root `requirements.txt`, and Linux system packages are declared in `packages.txt`.

The repository installs `fonts-dejavu-core` so the PDF generator can use the DejaVu Sans font for Arabic text on Community Cloud. Arabic PDF generation fails closed with an actionable error if the font or either shaping dependency is unavailable; it must not silently fall back to Helvetica. English PDF export does not require Arabic shaping dependencies. PDF and Excel downloads are generated independently, so failure of one format does not block the other.

## Supported runtime

- The project requires Python 3.11 or newer.
- CI validates Python 3.11, 3.12, and 3.13.
- Pillow 13.x is an explicit runtime requirement because the PDF/report dependency stack uses it.
- Do not deploy on an end-of-life Python version or downgrade Pillow below the version in `requirements.txt`.

Streamlit Community Cloud currently defaults to Python 3.12 and supports released Python versions that still receive security updates. It may forcibly upgrade apps using unsupported Python versions. The selected Python version is an app setting, not a value that can be changed by editing `requirements.txt`.

## Dependency updates

When `requirements.txt` changes, Community Cloud detects the dependency change and rebuilds the app environment. Allow several minutes for the new dependencies to install before judging the deployment.

If an app was originally deployed using an unsupported Python version, consult the current Streamlit Community Cloud settings and logs. Streamlit documents that changing the selected Python version of an existing app requires deleting and redeploying that app. Do not delete the production app unless its current Python version is confirmed to be unsupported and a redeployment plan is ready.

## Arabic PDF visual QA

Follow the detailed [Hosted Arabic PDF Visual QA checklist](ARABIC_PDF_HOSTED_QA.md) after deploying report-generation or font changes. Automated CI checks do not establish that Arabic shaping and bidirectional text look correct in the live app.

## Post-deployment smoke check

After each dependency or major UI update:

1. Open the live app and confirm the Arabic page loads.
2. Switch to English and confirm the interface loads.
3. Enter a small fictional project and confirm financial outputs appear.
4. Import one of the fictional JSON profiles and confirm it restores.
5. Download one PDF and one Excel report.
6. Inspect the PDF visually for Arabic shaping, right-to-left direction, numerals, and clipping. Confirm the DejaVu Sans font is embedded in the generated PDF.
7. Open the exported workbook and confirm sheets, formulas/text, and Arabic labels display correctly.
8. Temporarily validate the missing-font and missing-shaper error paths in automated tests; confirm the Excel download remains available when Arabic PDF generation fails.
8. Review Community Cloud logs if startup or report generation fails.

The GitHub Actions Streamlit smoke test verifies that the app initializes in Arabic and English. It does not replace the visual checks above on the hosted deployment.
