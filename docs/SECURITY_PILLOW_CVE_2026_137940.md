# Temporary Pillow ImageMath security exception

**Status checked:** 2026-12-24  
**Affected dependency:** Pillow 13.0.0  
**Advisory:** [GHSA-rr9w-vmjp-9cg9](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9)  
**Upstream package:** [Pillow on PyPI](https://pypi.org/project/Pillow/)

## Verified facts

- The upstream Pillow advisory was published on 2026-12-21. It lists versions through 13.0.0 as affected and 13.1.0 as patched. The described failure is a hardware divide exception in the integer divide/modulo operators in `PIL.ImageMath` when a mode-I image contains `INT32_MIN` and the operation uses `-1`.
- On 2026-12-23, the repository's GitHub Actions dependency installation attempted to satisfy `Pillow>=13.1.0,<14.0` and failed. The package index response shown in the job log listed releases only through 13.0.0; pip ended with `No matching distribution found`. This is evidence about the index available to that runner at that time, not a claim that all package mirrors are identical.
- The repository's application source currently has no static import or use of `PIL.ImageMath`. A regression test scans `app.py`, `app_ui/`, and `core/` using Python's AST and fails if that API is imported or dynamically imported.

## Temporary CI treatment

The dependency audit temporarily ignores only `CVE-2026-137940`. The exception is not a claim that Pillow 13.0.0 is patched. It records a narrowly scoped residual risk while the upstream patched version is not installable in the CI environment.

The application must not add `PIL.ImageMath` imports or calls while this exception exists. The AST regression test is part of the normal unit-test suite. The ignore must be removed as soon as a patched stable Pillow release is available from the configured package index and the direct dependency floor can be raised to that release.

## Residual risk and boundaries

- This guard addresses the specific application call path described by GHSA-rr9w-vmjp-9cg9; it does not make Pillow 13.0.0 generally vulnerability-free.
- Static analysis cannot prove that arbitrary third-party dependency internals never invoke ImageMath. The known advisory requires an application call to the affected ImageMath operation on attacker-controlled mode-I image data; no such application call exists in the scanned source.
- Do not use this exception as a template for unrelated vulnerabilities. Reassess the advisory, installed Pillow version, and package-index availability before extending or removing it.
- No customer data, financial calculations, project profiles, or report formats are changed by this mitigation.
