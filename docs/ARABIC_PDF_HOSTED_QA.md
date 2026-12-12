# Hosted Arabic PDF visual QA

This checklist is intentionally separate from automated PDF-generation tests.
A successful unit test proves that a PDF can be generated; it does not prove
that Arabic glyphs, bidirectional text, or layout look correct in the hosted
Streamlit environment.

## Test procedure

1. Open the deployed application: https://arabic-feasibility-ai.streamlit.app/
2. Select Arabic and enter only fictional test values.
3. Open the advanced annual model and generate a PDF report. If PDF generation reports a missing-font or shaping-dependency error, treat the PDF check as failed; do not distribute a partially rendered Arabic report. Confirm the Excel download remains available.
4. Open the downloaded PDF in a desktop PDF reader at 100% zoom.
5. Confirm the following cases visually:
   - Arabic words use connected glyph forms, not isolated characters.
   - Arabic sentences flow right-to-left and punctuation remains in a sensible position.
   - Mixed labels such as `NPV = 125,000 USD` remain readable and are not reversed incorrectly.
   - Arabic-Indic and Western digits remain legible and are not clipped.
   - Long project names and table headings wrap without overlapping adjacent cells.
   - Summary values, table borders, and page breaks do not clip content.
6. Confirm the PDF embeds DejaVu Sans. On a machine with Poppler installed, run
   `pdffonts feasibility_report.pdf` and look for an embedded DejaVu Sans font.
7. Repeat with English selected to confirm the Latin layout remains readable.
8. If any check fails, retain a redacted screenshot and the generated PDF as a
   bug report attachment. Never attach real customer financial information.

## Suggested fictional content

Use a project name containing both scripts, for example:

- Project name: `مشروع زراعي - Farm 2026`
- Summary label: `صافي القيمة الحالية NPV`
- Summary value: `125000 USD`
- Arabic sample sentence: `تقرير دراسة جدوى أولي - الإيرادات والتكاليف والأرباح`

## Evidence record

Record the deployment URL, date, selected app language, browser/PDF reader,
and pass/fail status for each check. Mark hosted visual QA complete only after
the actual deployed PDF has been opened and inspected. CI font-embedding checks
and Streamlit startup tests are supporting evidence, not substitutes for this
manual visual inspection.
