"""Every module must be importable first, in a fresh interpreter.

The test session imports app.models early (conftest), which hides circular imports
between models and the domain package; `python -m app.seed` does not.
"""

import subprocess
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize(
    "module",
    [
        "app.domain.grade_states",
        "app.domain.average_strategies",
        "app.domain.events",
        "app.domain.observers",
        "app.facades.gradebook",
        "app.seed",
        "app.main",
    ],
)
def test_module_imports_in_a_fresh_interpreter(module: str) -> None:
    result = subprocess.run(
        [sys.executable, "-c", f"import {module}"],
        cwd=BACKEND_DIR,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
