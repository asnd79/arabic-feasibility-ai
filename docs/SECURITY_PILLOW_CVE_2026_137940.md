# Temporary Pillow ImageMath security exception

**Status checked:** 2026-12-24  
**Installed dependency on main:** Pillow 13.0.0  
**GitHub Advisory Database:** [GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)  
**Upstream fix:** [Pillow PR #10641](https://github.com/python-pillow/Pillow/pull/10641)  
**Upstream release tracker:** [Pillow 13.1.0, scheduled for 2027-01-02](https://github.com/python-pillow/Pillow/issues/10276)

## Verified facts

- The GitHub Advisory Database entry was reviewed on 2026-12-24. It lists Pillow versions `<=13.0.0` as affected and **Patched versions: None**. The issue is a hardware divide exception in the integer divide/modulo operators in `PIL.ImageMath` when a mode-I image contains `INT32_MIN` and the operation uses `-1`.
- The upstream source correction was merged in Pillow PR #10641 on 2026-11-27 (merge commit `f1d7ae1`). A merged source fix is not the same as a published/installable package release.
- Pillow's upstream release tracker lists 13.1.0 for 2027-01-02. This is a scheduled date, not evidence that the release is already available.
- On 2026-12-23, this repository's GitHub Actions dependency installation attempted to satisfy `Pillow>=13.1.0,<14.0` and failed. The runner's package index listed releases only through 13.0.0; pip ended with `No matching distribution found`.
- The current `main` dependency audit on 2026-12-22 failed because it found CVE-2026-137940 in installed Pillow 13.0.0.
- The complete Git tree on `main` was inspected on 2026-12-24. All 12 Python application files found under `app.py` and `core/` were fetched and searched for `ImageMath`, `_imagingmath`, PIL imports, and dynamic import entry points; no matches were found. The AST regression test also scans `app_ui/` if that directory is introduced later.

## Temporary CI treatment

The dependency audit temporarily ignores only `CVE-2026-137940`. This is a documented, time-bounded risk acceptance, not a claim that Pillow 13.0.0 is patched or generally safe. The upstream fix exists in source, but the GitHub Advisory Database has not published a patched package version and the planned 13.1.0 release is still in the future.

The application must not add `PIL.ImageMath` imports or calls while this exception exists. The AST regression test is part of the normal unit-test suite. Remove the ignore and raise the direct Pillow floor in the same change once the stable patched release is published and installable from the configured package index.

## Residual risk and boundaries

- The advisory describes a specific call path: application code must execute ImageMath division or modulo with a `-1` operand on attacker-controlled mode-I image data. The scanned application code has no such call path.
- Static analysis of this repository cannot prove that arbitrary third-party dependency internals never invoke ImageMath. Pillow remains reported as vulnerable by the dependency audit until the package is updated.
- Do not use this exception as a template for unrelated vulnerabilities. Reassess the advisory, installed Pillow version, and package-index availability before extending or removing it.
- No customer data, financial calculations, project profiles, or report formats are changed by this mitigation.

## Removal checklist

1. Confirm Pillow 13.1.0 (or a later fixed stable release) is published by the upstream project and available from the configured package index.
2. Raise `Pillow>=13.1.0,<14.0` (or the then-current patched floor) in `requirements.txt`.
3. Remove `--ignore-vuln CVE-2026-137940` from CI and delete this temporary exception document.
4. Run dependency audit, compileall, unit tests, and core branch coverage on Python 3.11, 3.12, and 3.13, plus CodeQL, on the exact PR head.
