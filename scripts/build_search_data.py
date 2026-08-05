from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from chunkers import create_chunker
from morphology import create_analyzer, searchable_terms
from pdf_extract import extract_laboratories
from text_processing import Normalizer, load_stopwords, unique_in_order


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build static search data from the laboratory theme PDF.")
    parser.add_argument("--config", default="config/config.yaml")
    parser.add_argument("--pdf", default=None, help="Override the PDF path in config.yaml")
    parser.add_argument("--mecab-dic", default=None, help="Path to mecab-ipadic-NEologd")
    parser.add_argument("--allow-fallback", action="store_true", help="Use a regex preview analyzer if MeCab is unavailable")
    return parser.parse_args()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_revision(path: str | None) -> str | None:
    if not path:
        return None
    current = Path(path)
    for parent in [current, *current.parents]:
        if (parent / ".git").exists():
            try:
                return subprocess.check_output(
                    ["git", "-C", str(parent), "rev-parse", "HEAD"], text=True
                ).strip()
            except Exception:
                return None
    return None


def main() -> None:
    args = parse_args()
    project_root = Path(__file__).resolve().parents[1]
    config_path = (project_root / args.config).resolve()
    config: dict[str, Any] = yaml.safe_load(config_path.read_text(encoding="utf-8"))

    pdf_path = Path(args.pdf) if args.pdf else Path(config["document"]["source_pdf"])
    if not pdf_path.is_absolute():
        pdf_path = project_root / pdf_path
    pdf_path = pdf_path.resolve()
    if not pdf_path.exists():
        raise FileNotFoundError(pdf_path)

    normalizer = Normalizer.from_config(config["normalization"], project_root)
    stopwords_path = project_root / config["morphological_analysis"]["stopwords_file"]
    stopwords = load_stopwords(stopwords_path, normalizer)
    analyzer, analyzer_name = create_analyzer(
        config["morphological_analysis"],
        stopwords,
        normalizer,
        dictionary_override=args.mecab_dic,
        allow_fallback=args.allow_fallback,
    )

    laboratories = extract_laboratories(pdf_path, config)
    chunker = create_chunker(config["chunking"])
    raw_chunks = [chunk for lab in laboratories for chunk in chunker.split(lab)]

    chunks: list[dict[str, Any]] = []
    lexicon_pairs: list[tuple[str, str]] = []
    site_cfg_include_morphemes = bool(config.get("site", {}).get("include_morpheme_details", False))
    for document_order, raw in enumerate(raw_chunks):
        morphemes = analyzer.analyze(raw.text)
        terms = searchable_terms(morphemes, normalizer)
        for morpheme in morphemes:
            surface = normalizer.normalize(morpheme.surface)
            base = normalizer.normalize(morpheme.base)
            if surface:
                lexicon_pairs.append((surface, base or surface))
            if base:
                lexicon_pairs.append((base, base))
        payload = {
                "id": f"lab-{raw.lab_order:03d}-chunk-{raw.chunk_order:03d}",
                "teacher": raw.teacher,
                "labOrder": raw.lab_order,
                "chunkOrder": raw.chunk_order,
                "documentOrder": document_order,
                "startPage": raw.start_page,
                "endPage": raw.end_page,
                "text": raw.text,
                "normalizedText": normalizer.normalize(raw.text),
                "compactText": normalizer.compact(raw.text),
                "searchTerms": terms,
                "chunkMethod": raw.method,
            }
        if site_cfg_include_morphemes:
            payload["morphemes"] = [
                {"surface": m.surface, "base": m.base, "pos": m.pos} for m in morphemes
            ]
        chunks.append(payload)

    # Keep the first base mapping for a surface form; longer entries are scanned first in the browser.
    lexicon_map: dict[str, str] = {}
    for surface, base in lexicon_pairs:
        lexicon_map.setdefault(surface, base)
    lexicon = [
        {"surface": surface, "base": base}
        for surface, base in sorted(lexicon_map.items(), key=lambda item: (-len(item[0]), item[0]))
        if len(surface) >= int(config["morphological_analysis"].get("min_term_length", 2))
    ]

    site_cfg = config["site"]
    index_path = project_root / site_cfg["index_output"]
    lexicon_path = project_root / site_cfg["lexicon_output"]
    metadata_path = project_root / site_cfg["metadata_output"]
    glossary_source = project_root / site_cfg["glossary_source"]
    glossary_output = project_root / site_cfg["glossary_output"]
    for path in [index_path, lexicon_path, metadata_path, glossary_output]:
        path.parent.mkdir(parents=True, exist_ok=True)

    index_path.write_text(json.dumps(chunks, ensure_ascii=False, indent=2), encoding="utf-8")
    lexicon_path.write_text(json.dumps(lexicon, ensure_ascii=False, indent=2), encoding="utf-8")

    glossary_entries = (
        json.loads(glossary_source.read_text(encoding="utf-8"))
        if glossary_source.exists()
        else []
    )
    publish_statuses = set(
        config.get("glossary", {}).get("publish_statuses", ["approved"])
    )
    published_glossary = [
        entry
        for entry in glossary_entries
        if entry.get("status") in publish_statuses
        and entry.get("term")
        and entry.get("description")
    ]
    glossary_output.write_text(
        json.dumps(published_glossary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    metadata = {
        "title": config["document"]["title"],
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "sourceUrl": config["document"]["source_url"],
        "sourceSha256": sha256(pdf_path),
        "laboratoryCount": len(laboratories),
        "chunkCount": len(chunks),
        "lexiconCount": len(lexicon),
        "glossaryCount": len(published_glossary),
        "glossaryStatuses": sorted(publish_statuses),
        "analyzer": analyzer_name,
        "neologdRevision": git_revision(args.mecab_dic) or os.environ.get("NEOLOGD_REVISION"),
        "chunking": config["chunking"],
        "search": config["search"],
        "embedding": config["embedding"],
        "normalizationAliases": normalizer.aliases or {},
        "teachers": [lab.teacher for lab in laboratories],
    }
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Built {len(chunks)} chunks from {len(laboratories)} laboratory documents "
        f"using {analyzer_name}."
    )


if __name__ == "__main__":
    main()
