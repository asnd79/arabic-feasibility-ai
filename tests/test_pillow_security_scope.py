"""Security regression guard for Pillow GHSA-rr9w-vmjp-9cg9.

The advisory is triggered only when application code invokes ImageMath on
attacker-controlled mode-I image data. Keep this API out of the application
until a patched Pillow release is available and the dependency floor is raised.
"""
import ast
from pathlib import Path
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
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any(alias.name == "PIL.ImageMath" for alias in node.names):
                violations.append((node.lineno, "import PIL.ImageMath"))
        elif isinstance(node, ast.ImportFrom):
            if node.module == "PIL" and any(alias.name == "ImageMath" for alias in node.names):
                violations.append((node.lineno, "from PIL import ImageMath"))
        elif isinstance(node, ast.Call):
            function_path = _attribute_path(node.func)
            if function_path in {"importlib.import_module", "__import__"} and node.args:
                arg = node.args[0]
                if isinstance(arg, ast.Constant) and arg.value == "PIL.ImageMath":
                    violations.append((node.lineno, "dynamic import of PIL.ImageMath"))
        elif isinstance(node, ast.Attribute):
            if _attribute_path(node).startswith("PIL.ImageMath."):
                violations.append((node.lineno, "PIL.ImageMath API access"))
    return violations


class PillowImageMathSecurityTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
