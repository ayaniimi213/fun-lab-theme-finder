from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml


def publish_glossary(
    root: Path,
    config_path: str = "config/config.yaml",
    include_generated: bool = False,
) -> list[dict[str, Any]]:
    config = yaml.safe_load(
        (root / config_path).read_text(encoding="utf-8")
    )
    source = root / config["site"]["glossary_source"]
    output = root / config["site"]["glossary_output"]
    metadata_path = root / config["site"]["metadata_output"]

    entries = (
        json.loads(source.read_text(encoding="utf-8"))
        if source.exists()
        else []
    )
    statuses = set(
        config["glossary"].get(
            "publish_statuses",
            ["approved"],
        )
    )
    if include_generated:
        statuses.add("generated")

    published = [
        entry
        for entry in entries
        if entry.get("status") in statuses
        and entry.get("term")
        and entry.get("description")
    ]

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(
            published,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    metadata = (
        json.loads(
            metadata_path.read_text(encoding="utf-8")
        )
        if metadata_path.exists()
        else {}
    )
    metadata["glossaryCount"] = len(published)
    metadata["glossaryStatuses"] = sorted(statuses)
    metadata["glossaryUpdatedAt"] = (
        datetime.now(timezone.utc).isoformat()
    )
    metadata_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    metadata_path.write_text(
        json.dumps(
            metadata,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print(
        f"Published {len(published)} glossary entries "
        f"(statuses={sorted(statuses)}): {output}"
    )
    print(
        f"Updated metadata glossaryCount="
        f"{metadata['glossaryCount']}: {metadata_path}"
    )
    return published


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--config",
        default="config/config.yaml",
    )
    parser.add_argument(
        "--root",
        default=None,
        help=(
            "Project root. Defaults to the parent "
            "directory of this script."
        ),
    )
    parser.add_argument(
        "--include-generated",
        action="store_true",
        help=(
            "Publish generated glossary drafts in "
            "addition to approved entries."
        ),
    )
    args = parser.parse_args()

    root = (
        Path(args.root).resolve()
        if args.root
        else Path(__file__).resolve().parents[1]
    )
    publish_glossary(
        root=root,
        config_path=args.config,
        include_generated=args.include_generated,
    )


if __name__ == "__main__":
    main()
