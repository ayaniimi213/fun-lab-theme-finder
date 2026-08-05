from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def test_publish_glossary_updates_metadata_count(tmp_path):
    project = tmp_path / "project"
    (project / "config").mkdir(parents=True)
    (project / "docs/data").mkdir(parents=True)

    config = {
        "site": {
            "glossary_source": "config/glossary.json",
            "glossary_output": "docs/data/glossary.json",
            "metadata_output": "docs/data/meta.json",
        },
        "glossary": {
            "publish_statuses": ["approved"],
        },
    }
    (project / "config/config.yaml").write_text(
        yaml.safe_dump(
            config,
            allow_unicode=True,
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    entries = [
        {
            "term": "承認語",
            "description": "承認済みの説明",
            "status": "approved",
        },
        {
            "term": "生成語",
            "description": "自動生成した説明",
            "status": "generated",
        },
    ]
    (project / "config/glossary.json").write_text(
        json.dumps(
            entries,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (project / "docs/data/meta.json").write_text(
        json.dumps(
            {"title": "test"},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/publish_glossary.py"),
            "--root",
            str(project),
            "--include-generated",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        result.stdout + "\n" + result.stderr
    )

    published = json.loads(
        (project / "docs/data/glossary.json").read_text(
            encoding="utf-8"
        )
    )
    metadata = json.loads(
        (project / "docs/data/meta.json").read_text(
            encoding="utf-8"
        )
    )

    assert len(published) == 2
    assert metadata["glossaryCount"] == 2
    assert set(metadata["glossaryStatuses"]) == {
        "approved",
        "generated",
    }


def test_checked_in_metadata_matches_public_glossary():
    glossary = json.loads(
        (ROOT / "docs/data/glossary.json").read_text(
            encoding="utf-8"
        )
    )
    metadata = json.loads(
        (ROOT / "docs/data/meta.json").read_text(
            encoding="utf-8"
        )
    )
    assert metadata["glossaryCount"] == len(glossary)
