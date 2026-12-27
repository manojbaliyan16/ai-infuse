"""Save the scraped text of one page as a test fixture.

Usage (from the project folder):
    ../../.venv/bin/python dev/save_fixture.py wikipedia_python "https://en.wikipedia.org/wiki/Python_(programming_language)"
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the project folder, for the summarizer package

import sys
from pathlib import Path

from summarizer.reading.scraper import fetch_page

FIXTURES = Path(__file__).resolve().parents[1] / "tests" / "fixtures"


def main(name: str, url: str) -> None:
    page = fetch_page(url)
    FIXTURES.mkdir(parents=True, exist_ok=True)
    target = FIXTURES / f"{name}.txt"
    target.write_text(page.text, encoding="utf-8")
    print(f"saved {len(page.text)} characters to {target}")
    tail = " ".join(page.text[-80:].split())
    print(f"STOP COPYING after this text (the scraper keeps nothing beyond it): ...{tail}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
