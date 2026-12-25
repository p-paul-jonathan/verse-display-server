"""The built stylesheet matches its source."""
import os
import re
import shutil
import subprocess

import pytest

from helpers import ROOT


def test_app_css_is_up_to_date(tmp_path):
    npx = shutil.which("npx")
    if not npx:
        pytest.skip("Node.js is not installed")
    built = tmp_path / "app.css"
    result = subprocess.run(
        [npx, "--yes", "tailwindcss@3.4.17", "-i", "styles/app.css", "-o", str(built), "--minify"],
        cwd=ROOT, env={**os.environ, "npm_config_prefer_offline": "true", "npm_config_fetch_retries": "0"},
        stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=120,
    )
    if not built.exists():
        # npm reports its own problems this way; Tailwind's look different.
        if re.search("^npm err", result.stderr, re.I | re.M):
            pytest.skip("Tailwind could not be downloaded")
        pytest.fail(result.stderr)
    assert built.read_text(encoding="utf-8").split() == (
        ROOT / "static/app.css").read_text(encoding="utf-8").split(), (
        "static/app.css is out of date. Rebuild it as described in README.md.")
