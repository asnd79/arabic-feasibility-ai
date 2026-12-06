# Security Policy

## Supported versions

Security fixes are currently provided for the latest code on the `main` branch. This project is an early-stage open-source tool; no formal long-term support window is offered.

Automated safeguards include CodeQL static analysis on pull requests and pushes to `main`, a weekly CodeQL scan, weekly Dependabot dependency updates, a `pip-audit` check of runtime and development dependencies, and a Python 3.11–3.13 test matrix with an 85% minimum branch-coverage gate for `core/`.

## Reporting a vulnerability

Please do **not** report exploitable vulnerabilities in a public GitHub issue.

If GitHub private vulnerability reporting is enabled for this repository, use the repository's **Security** tab and choose **Report a vulnerability**. If that option is unavailable, contact the repository maintainer privately through the contact method listed on the maintainer's GitHub profile before sharing sensitive technical details.

Please include:
- A concise description of the affected component and potential impact.
- Reproduction steps or a proof of concept, where safe.
- The affected commit, version, or deployment.
- Any suggested mitigation.

Please allow a reasonable period for investigation and a fix before public disclosure. Do not include real customer data, credentials, access tokens, or other secrets in reports.

## Scope and data handling

The application currently supports user-managed JSON project files and does not provide a permanent multi-user cloud database. Treat project files and financial assumptions as confidential business information. Do not upload real client data to public issues, pull requests, or discussions.
