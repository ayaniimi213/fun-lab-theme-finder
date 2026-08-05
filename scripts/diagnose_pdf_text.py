from __future__ import annotations

import argparse
from pathlib import Path

import fitz

from text_processing import CONTROL_CHARACTER_RE


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf")
    args = parser.parse_args()

    pdf = Path(args.pdf)
    count = 0
    pages: list[int] = []

    with fitz.open(pdf) as document:
        for page_number, page in enumerate(document, start=1):
            text = page.get_text()
            found = len(CONTROL_CHARACTER_RE.findall(text))
            if found:
                count += found
                pages.append(page_number)

    print(f"control_character_count={count}")
    print(f"pages={pages}")


if __name__ == "__main__":
    main()
