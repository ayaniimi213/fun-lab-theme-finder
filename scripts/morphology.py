from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from text_processing import Normalizer, sanitize_control_characters, unique_in_order


@dataclass(slots=True)
class Morpheme:
    surface: str
    base: str
    pos: str


class MecabAnalyzer:
    def __init__(
        self,
        dictionary_path: str | None,
        target_pos: set[str],
        stopwords: set[str],
        normalizer: Normalizer,
        min_length: int = 2,
        keep_single_ascii: bool = False,
    ) -> None:
        try:
            import MeCab
        except ImportError as exc:
            raise RuntimeError("mecab-python3 is not installed") from exc
        # mecab-python3 wheels can look for a mecabrc file under /usr/local/etc,
        # while Google Colab installs the system MeCab configuration elsewhere.
        # The official mecab-python3 custom-dictionary example therefore disables
        # mecabrc explicitly and supplies the dictionary path with -d.
        args_parts = ["-r", "/dev/null"]
        resolved_dictionary: Path | None = None
        if dictionary_path:
            resolved_dictionary = Path(dictionary_path).expanduser().resolve()
            required_files = ["dicrc", "sys.dic", "unk.dic", "char.bin", "matrix.bin"]
            missing = [name for name in required_files if not (resolved_dictionary / name).exists()]
            if missing:
                raise RuntimeError(
                    "The MeCab dictionary directory is incomplete: "
                    f"{resolved_dictionary}. Missing: {', '.join(missing)}"
                )
            args_parts.extend(["-d", str(resolved_dictionary)])
        args = " ".join(shlex.quote(part) for part in args_parts)
        try:
            self.tagger = MeCab.Tagger(args)
            # Force dictionary initialization here so that configuration errors are
            # reported before the PDF processing loop starts.
            self.tagger.parse("")
        except Exception as exc:
            raise RuntimeError(
                "Failed to initialize MeCab. "
                f"arguments={args!r}, dictionary={resolved_dictionary or 'default'}"
            ) from exc
        self.target_pos = target_pos
        self.stopwords = stopwords
        self.normalizer = normalizer
        self.min_length = min_length
        self.keep_single_ascii = keep_single_ascii

    def analyze(self, text: str) -> list[Morpheme]:
        text = sanitize_control_characters(text)
        parsed = self.tagger.parse(text)
        result: list[Morpheme] = []
        for line in parsed.splitlines():
            if line == "EOS" or "\t" not in line:
                continue
            surface, feature_text = line.split("\t", 1)
            features = feature_text.split(",")
            pos = features[0] if features else ""
            if pos not in self.target_pos:
                continue
            base = features[6] if len(features) > 6 and features[6] not in {"", "*"} else surface
            normalized = self.normalizer.normalize(base)
            if normalized in self.stopwords:
                continue
            if len(normalized) < self.min_length:
                if not (self.keep_single_ascii and re.fullmatch(r"[a-z0-9]", normalized)):
                    continue
            result.append(Morpheme(surface=surface, base=base, pos=pos))
        return result


class RegexFallbackAnalyzer:
    """Preview-only fallback used when MeCab is unavailable.

    It intentionally does not claim to reproduce MeCab. GitHub Actions runs the strict
    MeCab+NEologd builder before deployment.
    """

    TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9+.#/-]*|[ァ-ヶー]{2,}|[一-龥々〆ヵヶ]{2,}")

    def __init__(self, stopwords: set[str], normalizer: Normalizer, min_length: int = 2):
        self.stopwords = stopwords
        self.normalizer = normalizer
        self.min_length = min_length

    def analyze(self, text: str) -> list[Morpheme]:
        text = sanitize_control_characters(text)
        result: list[Morpheme] = []
        for surface in self.TOKEN_RE.findall(text):
            normalized = self.normalizer.normalize(surface)
            if len(normalized) < self.min_length or normalized in self.stopwords:
                continue
            result.append(Morpheme(surface=surface, base=surface, pos="fallback"))
        return result


def create_analyzer(
    config: dict[str, Any],
    stopwords: set[str],
    normalizer: Normalizer,
    dictionary_override: str | None = None,
    allow_fallback: bool = False,
):
    dictionary_path = dictionary_override or config.get("dictionary_path")
    try:
        return (
            MecabAnalyzer(
                dictionary_path=dictionary_path,
                target_pos=set(config.get("target_pos", ["名詞", "動詞", "形容詞"])),
                stopwords=stopwords,
                normalizer=normalizer,
                min_length=int(config.get("min_term_length", 2)),
                keep_single_ascii=bool(config.get("keep_single_ascii_term", False)),
            ),
            "mecab-neologd" if dictionary_path else "mecab-default",
        )
    except Exception:
        if not allow_fallback:
            raise
        return RegexFallbackAnalyzer(stopwords, normalizer, int(config.get("min_term_length", 2))), "regex-fallback"


def searchable_terms(morphemes: list[Morpheme], normalizer: Normalizer) -> list[str]:
    values: list[str] = []
    for morpheme in morphemes:
        values.append(normalizer.normalize(morpheme.base))
        values.append(normalizer.normalize(morpheme.surface))
    return unique_in_order(value for value in values if value)
