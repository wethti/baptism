"""Lightweight Odoo manifest validation.

Walks `odoo_modules/`, parses each `__manifest__.py` as a Python literal, and
checks the module declares a minimum set of fields with sensible types. Run in
CI before any module is installed against a real Odoo image.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULES_DIR = REPO_ROOT / "odoo_modules"

REQUIRED_FIELDS: dict[str, type | tuple[type, ...]] = {
    "name": str,
    "version": str,
    "summary": str,
    "license": str,
    "depends": list,
    "installable": bool,
}


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)


def validate_module(module_dir: Path) -> list[str]:
    errors: list[str] = []
    manifest_path = module_dir / "__manifest__.py"
    init_path = module_dir / "__init__.py"

    if not manifest_path.exists():
        errors.append(f"{module_dir.name}: missing __manifest__.py")
        return errors
    if not init_path.exists():
        errors.append(f"{module_dir.name}: missing __init__.py")

    try:
        manifest = ast.literal_eval(manifest_path.read_text())
    except (SyntaxError, ValueError) as exc:
        errors.append(f"{module_dir.name}: __manifest__.py is not a literal dict ({exc})")
        return errors

    if not isinstance(manifest, dict):
        errors.append(f"{module_dir.name}: __manifest__.py must be a dict")
        return errors

    for field, expected_type in REQUIRED_FIELDS.items():
        if field not in manifest:
            errors.append(f"{module_dir.name}: missing required field '{field}'")
            continue
        if not isinstance(manifest[field], expected_type):
            errors.append(
                f"{module_dir.name}: field '{field}' must be {expected_type}, "
                f"got {type(manifest[field]).__name__}"
            )

    if "depends" in manifest and isinstance(manifest["depends"], list):
        for dep in manifest["depends"]:
            if not isinstance(dep, str):
                errors.append(f"{module_dir.name}: 'depends' must be a list of strings")
                break

    version = manifest.get("version")
    if isinstance(version, str) and not version.startswith("17."):
        errors.append(
            f"{module_dir.name}: version '{version}' should start with '17.' (Odoo 17)"
        )

    return errors


def main() -> int:
    if not MODULES_DIR.is_dir():
        fail(f"odoo_modules directory not found at {MODULES_DIR}")
        return 1

    module_dirs = sorted(p for p in MODULES_DIR.iterdir() if p.is_dir())
    if not module_dirs:
        fail("no Odoo modules found under odoo_modules/")
        return 1

    all_errors: list[str] = []
    for module_dir in module_dirs:
        errs = validate_module(module_dir)
        all_errors.extend(errs)

    if all_errors:
        for err in all_errors:
            fail(err)
        return 1

    print(f"OK — validated {len(module_dirs)} Odoo modules")
    return 0


if __name__ == "__main__":
    sys.exit(main())
