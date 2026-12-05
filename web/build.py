"""Assemble the static site: `uv run python web/build.py [output folder]`.

Copies the page, the modules of the tdsm package that it uses, and an example
workbook into one folder (default `_site`), ready to be served by any static
web server such as GitHub Pages.
"""

import shutil
import sys
import tomllib
from pathlib import Path

WEB = Path(__file__).parent
ROOT = WEB.parent
PAGE_FILES = ["index.html", "style.css", "menu.js", "main.py", "pyscript.toml"]
EXAMPLE = ROOT / "tests" / "fixtures" / "random.xlsx"
ICON = ROOT / "docs" / "icon.svg"


def package_modules() -> list[str]:
    """The tdsm modules listed in pyscript.toml, e.g. 'mesh.py'."""
    files = tomllib.loads((WEB / "pyscript.toml").read_text())["files"]
    return [Path(source).name for source in files if source.startswith("./tdsm/")]


def build(target: Path) -> Path:
    if target.exists():
        shutil.rmtree(target)
    (target / "tdsm").mkdir(parents=True)
    for name in PAGE_FILES:
        shutil.copy(WEB / name, target / name)
    for name in package_modules():
        shutil.copy(ROOT / "src" / "tdsm" / name, target / "tdsm" / name)
    shutil.copy(EXAMPLE, target / "example.xlsx")
    shutil.copy(ICON, target / "icon.svg")
    (target / ".nojekyll").touch()  # serve the files as they are
    return target


if __name__ == "__main__":
    site = build(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "_site")
    print(f"Site written to {site}")
