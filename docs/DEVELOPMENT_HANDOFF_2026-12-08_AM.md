# Development handoff — 2026-12-08 morning

## Product principle
«كل يوم يجب أن يصبح Arabic Feasibility AI أفضل تقنياً، وأكثر موثوقية بالبيانات، وأقرب إلى عميل يدفع أكثر مقابل استخدامه.»

## Repository state at handoff
- Repository: `asnd79/arabic-feasibility-ai`
- Default branch: `main`
- Working branch: `feature/evidence-provenance-foundation`
- Pull request: [#91 — Add evidence provenance, source catalog, and data sources UI](https://github.com/asnd79/arabic-feasibility-ai/pull/91)
- PR remains draft and unmerged. No deployment was performed.
- Main was last observed at `de7b1ade0fa2dd59d971607c6bde8822a7b6a75f`.
- Working-branch head before this handoff note: `691c3150023ebbca480503a8713237105f03f958`.

## Completed in this session
1. Rechecked repository metadata, open PRs, open issues, PR reviews, and review threads.
2. Confirmed the earlier PR head `8f9444a8c94b2a8efba8ba8fcbea5e350aaf2fbd` had passing Tests and CodeQL runs (#47938207820 and #47938208051).
3. Reviewed the 12-entry Egypt/Saudi source discovery registry and source catalog validation.
4. Hardened source URL validation to reject embedded credentials.
5. Added a chronology invariant: a source's `last_verified_on` cannot be later than `registry_updated_on`.
6. Added regression tests for both new validation rules.
7. Rewrote `docs/SOURCE_REGISTRY.md` to describe all 12 institutions and their limits, including dataset-specific CAPMAS access, GASTAT written-permission requirements for specified republication, and the untested SAMA API.
8. Updated PR #91 description to reflect current source and reuse boundaries.

## External source review
Official pages located during this session:
- CAPMAS Central Data Catalog: https://metadata.capmas.gov.eg/en/index.php/catalog
- MPED national accounts and publications: https://www.mped.gov.eg/?lang=en
- GASTAT dissemination policy: https://stats.gov.sa/en/w/policies-of-saudi-arabia-s-statistics-dissemination-1
- SAMA Open Data Portal summary: https://www.sama.gov.sa/en-US/Statistics/Pages/Summary.aspx
- GAFI electronic incorporation: https://gafi.gov.eg/en/contenttemplate/ca1b9d8b-76d1-46dc-a677-eb4ba5ccaae3
- IDA industrial laws: https://ida.gov.eg/en/laws
- Egypt Ministry of Labour legislation: https://www.labour.gov.eg/en/laws-and-legislations/
- Invest Saudi registration service: https://investsaudi.sa/e-services/registering_investment
- HRSD Labour Law: https://www.hrsd.gov.sa/knowledge-centre/decisions-and-regulations/regulation-and-procedures/
- ZATCA VAT: https://zatca.gov.sa/en/RulesRegulations/VAT/Pages/About-Vat.aspx
- EEAA EIA service: https://www.eeaa.gov.eg/Service/67/171/index
- NCEC facility environmental permit: https://ncec.gov.sa/en/OurDomains/Pages/EnvironmentalPermitFacilities.aspx

These are discovery pages, not proof that any particular dataset is ingested or commercially reusable. GASTAT's policy is especially important: specified republication of official statistics requires prior coordination and written permission/official email approval. CAPMAS catalog entries show dataset-level access distinctions, including licensed files. Do not promote any source to ingestion-ready without endpoint testing and explicit reuse-rights evidence.

## CI status at handoff
For head `691c3150023ebbca480503a8713237105f03f958`:
- Tests run #47999493655 — in progress at last check.
- CodeQL run #47999493410 — in progress at last check.
- Do not mark the current head validated until both complete successfully.
- Hosted Arabic PDF visual QA remains open (issue #42).

## Evening-session priorities
1. First inspect the live branch head and current run results; do not assume this handoff SHA is still current.
2. If CI failed, inspect logs and fix the root cause before adding features.
3. Review PR #91 for code-level regressions and stale docs, especially the very broad report/UI changes.
4. Investigate why the PR reports `mergeable=false`; do not merge while unresolved or while CI is incomplete.
5. Continue dataset-level verification only where access and reuse terms can be demonstrated. Keep source statuses conservative.
6. Work toward a user-friendly guided evidence workflow, but avoid new feature breadth until tests and report correctness are stable.
7. Keep issue #42 open until hosted Arabic RTL PDF output is visually inspected; keep issue #45 open until branch protection is actually configured.

## Commercial evidence still missing
No real paying-customer interviews, retention measurements, conversion data, or validated willingness-to-pay results were collected in this session. Do not present these as established product traction. The fictional customer journey remains a software test only.
