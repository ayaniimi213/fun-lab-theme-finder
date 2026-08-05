from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run_extractor(*extra: str):
    return subprocess.run(
        [
            sys.executable,
            "scripts/extract_glossary_candidates.py",
            "--max-candidates",
            "20",
            *extra,
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


def test_candidate_extraction_uses_search_terms():
    result = run_extractor()
    assert result.returncode == 0, (
        result.stdout + "\n" + result.stderr
    )
    assert (
        "search-index.json searchTerms"
        in result.stdout
    )

    output = (
        ROOT
        / "work/glossary-candidates.json"
    )
    candidates = json.loads(
        output.read_text(encoding="utf-8")
    )
    assert candidates
    assert all(
        item.get("term") for item in candidates
    )


def test_legacy_mecab_argument_is_accepted():
    result = run_extractor(
        "--mecab-dic",
        "/unused/path",
    )
    assert result.returncode == 0, (
        result.stdout + "\n" + result.stderr
    )
