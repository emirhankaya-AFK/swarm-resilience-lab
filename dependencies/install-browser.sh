#!/usr/bin/env bash
set -euo pipefail
python -m pip install --no-deps -r dependencies/browser-requirements.txt
python -m pip check
bash dependencies/install-locked-apt.sh dependencies/chromium-noble-amd64.lock
python -m playwright install chromium
python - <<'PY'
from importlib.metadata import version
from pathlib import Path
from playwright.sync_api import sync_playwright
for row in Path("dependencies/browser-requirements.txt").read_text().splitlines():
    name, expected = row.split("==")
    assert version(name) == expected
with sync_playwright() as p:
    browser = p.chromium.launch()
    assert browser.version == "143.0.7499.4", browser.version
    browser.close()
print("LOCKED_BROWSER=PASS 143.0.7499.4")
PY
