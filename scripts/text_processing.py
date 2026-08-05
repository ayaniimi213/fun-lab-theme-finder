from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

HYPHENS = "‐‑‒–—―−－﹘﹣"
BULLET_CHARS = "●•◦▪▫■□◆◇・"
TERMINAL_CHARS = "。．.!！?？」』）)]】〉》\"'"
CONTROL_CHARACTER_RE = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x9F]")



def sanitize_control_characters(text: str) -> str:
    """Replace PDF-origin control characters with ordinary spaces."""
    return CONTROL_CHARACTER_RE.sub(" ", text)


@dataclass(slots=True)
class Normalizer:
    unicode_form: str = "NFKC"
    lowercase_alphabet: bool = True
    normalize_hyphens: bool = True
    collapse_spaces: bool = True
    aliases: dict[str, str] | None = None

    @classmethod
    def from_config(cls, config: dict, project_root: Path) -> "Normalizer":
        aliases_path = project_root / config.get("aliases_file", "config/aliases.json")
        aliases: dict[str, str] = {}
        if aliases_path.exists():
            aliases = json.loads(aliases_path.read_text(encoding="utf-8"))
        obj = cls(
            unicode_form=config.get("unicode_form", "NFKC"),
            lowercase_alphabet=config.get("lowercase_alphabet", True),
            normalize_hyphens=config.get("normalize_hyphens", True),
            collapse_spaces=config.get("collapse_spaces", True),
            aliases={},
        )
        obj.aliases = {obj._basic(k): obj._basic(v) for k, v in aliases.items()}
        return obj

    def _basic(self, text: str) -> str:
        text = sanitize_control_characters(text)
        text = unicodedata.normalize(self.unicode_form, text)
        if self.normalize_hyphens:
            text = text.translate(str.maketrans({c: "-" for c in HYPHENS}))
        if self.lowercase_alphabet:
            text = text.lower()
        if self.collapse_spaces:
            text = re.sub(r"\s+", " ", text).strip()
        return text

    def normalize(self, text: str) -> str:
        text = self._basic(text)
        if self.aliases:
            # Longer spellings first so that "生成 ai" is handled before "ai".
            for source in sorted(self.aliases, key=len, reverse=True):
                text = text.replace(source, self.aliases[source])
        return text

    def compact(self, text: str) -> str:
        return re.sub(r"\s+", "", self.normalize(text))


def load_stopwords(path: Path, normalizer: Normalizer) -> set[str]:
    words: set[str] = set()
    for raw in path.read_text(encoding="utf-8").splitlines():
        word = raw.strip()
        if not word or word.startswith("#"):
            continue
        words.add(normalizer.normalize(word))
    return words


def smart_join(left: str, right: str) -> str:
    """Join wrapped PDF lines without inserting spaces inside Japanese words."""
    if not left:
        return right
    if not right:
        return left
    needs_space = bool(
        re.search(r"[A-Za-z0-9]$", left)
        and re.match(r"^[A-Za-z0-9]", right)
    )
    return left + (" " if needs_space else "") + right


def preserve_bullets(text: str) -> str:
    # The PDF often places multiple black-circle bullets on a single visual line.
    text = re.sub(r"(?<!^)●", "\n●", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def looks_incomplete(text: str) -> bool:
    stripped = text.rstrip()
    return bool(stripped) and stripped[-1] not in TERMINAL_CHARS


def sentence_split(text: str) -> list[str]:
    parts = re.split(r"(?<=[。．.!！?？])", text)
    return [p.strip() for p in parts if p.strip()]


def unique_in_order(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result
