"""Security regression guard for Pillow GHSA-rr9w-vmjp-9cg9.

The advisory is triggered only when application code invokes ImageMath on
attacker-controlled mode-I image data. Keep this API out of the application
until a patched Pillow release is available and the dependency floor is raised.
"""
import ast
from pathlib import Path
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOTS = (ROOT / "app.py", ROOT / "app_ui", ROOT / "core")


def _attribute_path(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    return ".".join(reversed(parts))


def _image_math_violations(source_path):
    tree = ast.parse(source_path.read_text(encoding="utf-8"), filename=str(source_path))
    violations = []
    pil_aliases = {"PIL"}
    imagemath_aliases = {"PIL.ImageMath"}
    importlib_aliases = {"importlib"}
    dynamic_import_aliases = {"__import__"}
    getattr_aliases = {"getattr", "builtins.getattr"}

    # Resolve common aliases before inspecting attribute access and calls.
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "PIL":
                    pil_aliases.add(alias.asname or "PIL")
                elif alias.name == "PIL.ImageMath":
                    imagemath_aliases.add(alias.asname or "ImageMath")
                    violations.append((node.lineno, "import PIL.ImageMath"))
                elif alias.name == "importlib":
                    importlib_aliases.add(alias.asname or "importlib")
        elif isinstance(node, ast.ImportFrom):
            if node.module == "PIL.ImageMath":
                violations.append((node.lineno, "import from PIL.ImageMath"))
            elif node.module == "PIL":
                for alias in node.names:
                    if alias.name == "ImageMath":
                        imagemath_aliases.add(alias.asname or "ImageMath")
                        violations.append((node.lineno, "from PIL import ImageMath"))
            elif node.module == "importlib":
                for alias in node.names:
                    if alias.name == "import_module":
                        dynamic_import_aliases.add(alias.asname or "import_module")
            elif node.module == "builtins":
                for alias in node.names:
                    if alias.name == "getattr":
                        getattr_aliases.add(alias.asname or "getattr")

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            function_path = _attribute_path(node.func)
            # Catch literal reflective access that bypasses ordinary Attribute nodes.
            if function_path in getattr_aliases and len(node.args) >= 2:
                target_path = _attribute_path(node.args[0])
                attribute_arg = node.args[1]
                if (
                    target_path in pil_aliases
                    and isinstance(attribute_arg, ast.Constant)
                    and attribute_arg.value == "ImageMath"
                ):
                    violations.append((node.lineno, "reflective access to PIL.ImageMath"))
            is_dynamic_import = (
                function_path in dynamic_import_aliases
                or function_path in {
                    f"{alias}.import_module" for alias in importlib_aliases
                }
            )
            if is_dynamic_import and node.args:
                arg = node.args[0]
                if (
                    isinstance(arg, ast.Constant)
                    and isinstance(arg.value, str)
                    and (arg.value == "PIL.ImageMath" or arg.value.startswith("PIL.ImageMath."))
                ):
                    violations.append((node.lineno, "dynamic import of PIL.ImageMath"))
        elif isinstance(node, ast.Attribute):
            path = _attribute_path(node)
            if any(
                path == f"{alias}.ImageMath" or path.startswith(f"{alias}.ImageMath.")
                for alias in pil_aliases
            ) or any(
                path == alias or path.startswith(f"{alias}.")
                for alias in imagemath_aliases
            ):
                violations.append((node.lineno, "PIL.ImageMath API access"))

    # Keep reports deterministic and avoid duplicate findings for nested AST nodes.
    return sorted(set(violations))


class PillowImageMathSecurityTests(unittest.TestCase):
    def _assert_source_detected(self, source):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", encoding="utf-8"
        ) as handle:
            handle.write(source + "\n")
            handle.flush()
            self.assertTrue(_image_math_violations(Path(handle.name)))

    def test_application_does_not_import_or_call_vulnerable_imagemath_api(self):
        python_files = []
        for root in SOURCE_ROOTS:
            if root.is_file() and root.suffix == ".py":
                python_files.append(root)
            elif root.is_dir():
                python_files.extend(sorted(root.rglob("*.py")))

        violations = []
        for path in python_files:
            for line, reason in _image_math_violations(path):
                violations.append(f"{path.relative_to(ROOT)}:{line}: {reason}")

        self.assertEqual(
            violations,
            [],
            "Pillow ImageMath is prohibited while GHSA-rr9w-vmjp-9cg9 "
            "is unresolved for the installable Pillow version:\n" + "\n".join(violations),
        )

    def test_guard_detects_direct_from_submodule_imports(self):
        for source in (
            "from PIL.ImageMath import eval",
            "from PIL.ImageMath import *",
        ):
            with self.subTest(source=source):
                self._assert_source_detected(source)

    def test_guard_detects_aliases_and_dynamic_imports(self):
        for source in (
            "import PIL as pil\npil.ImageMath.lambda_eval(lambda args: 1)",
            "from PIL import ImageMath as im\nim.eval('a', a=image)",
            "import importlib as il\nil.import_module('PIL.ImageMath')",
            "from importlib import import_module as load\nload('PIL.ImageMath')",
            "__import__('PIL.ImageMath')",
            "getattr(PIL, 'ImageMath').eval('a', a=image)",
            "import PIL as pil\ngetattr(pil, 'ImageMath').lambda_eval(lambda args: 1)",
            "from builtins import getattr as resolve\nresolve(PIL, 'ImageMath').eval('a', a=image)",
        ):
            with self.subTest(source=source):
                self._assert_source_detected(source)

    def test_guard_allows_unrelated_pillow_and_importlib_apis(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", encoding="utf-8"
        ) as handle:
            handle.write("from PIL import Image\nimport importlib.util\n")
            handle.flush()
            self.assertEqual(_image_math_violations(Path(handle.name)), [])


if __name__ == "__main__":
    unittest.main()
