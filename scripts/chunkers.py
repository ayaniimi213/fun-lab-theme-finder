from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from pdf_extract import LaboratoryDocument, Paragraph
from text_processing import sentence_split, smart_join


@dataclass(slots=True)
class RawChunk:
    teacher: str
    lab_order: int
    chunk_order: int
    start_page: int
    end_page: int
    text: str
    method: str


class Chunker(Protocol):
    def split(self, lab: LaboratoryDocument) -> list[RawChunk]: ...


class ParagraphChunker:
    def __init__(self, min_chars: int, max_chars: int):
        self.min_chars = min_chars
        self.max_chars = max_chars

    def _split_long(self, paragraph: Paragraph) -> list[tuple[str, int, int]]:
        if len(paragraph.text) <= self.max_chars:
            return [(paragraph.text, paragraph.start_page, paragraph.end_page)]
        sentences = sentence_split(paragraph.text)
        parts: list[str] = []
        current = ""
        for sentence in sentences:
            if current and len(current) + len(sentence) > self.max_chars:
                parts.append(current)
                current = sentence
            else:
                current = smart_join(current, sentence)
        if current:
            parts.append(current)
        # A paragraph with no sentence punctuation still needs a deterministic split.
        if len(parts) == 1 and len(parts[0]) > self.max_chars:
            text = parts[0]
            parts = [text[i : i + self.max_chars] for i in range(0, len(text), self.max_chars)]
        return [(part, paragraph.start_page, paragraph.end_page) for part in parts]

    def split(self, lab: LaboratoryDocument) -> list[RawChunk]:
        units: list[tuple[str, int, int]] = []
        for paragraph in lab.paragraphs:
            units.extend(self._split_long(paragraph))

        # Short headings are attached to the following paragraph, avoiding heading-only results.
        merged: list[tuple[str, int, int]] = []
        pending: tuple[str, int, int] | None = None
        for text, start, end in units:
            if len(text) < self.min_chars:
                if pending is None:
                    pending = (text, start, end)
                else:
                    pending = (pending[0] + "\n" + text, pending[1], end)
                continue
            if pending:
                text = pending[0] + "\n" + text
                start = pending[1]
                pending = None
            merged.append((text, start, end))
        if pending:
            if merged:
                text, start, _ = merged[-1]
                merged[-1] = (text + "\n" + pending[0], start, pending[2])
            else:
                merged.append(pending)

        return [
            RawChunk(lab.teacher, lab.lab_order, i, start, end, text, "paragraph")
            for i, (text, start, end) in enumerate(merged)
        ]


class FixedCharacterChunker:
    def __init__(self, chunk_size: int, overlap: int, min_chars: int):
        if overlap >= chunk_size:
            raise ValueError("overlap_chars must be smaller than max_chars")
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.min_chars = min_chars

    def split(self, lab: LaboratoryDocument) -> list[RawChunk]:
        text = "\n\n".join(p.text for p in lab.paragraphs)
        step = self.chunk_size - self.overlap
        chunks: list[RawChunk] = []
        for start in range(0, len(text), step):
            part = text[start : start + self.chunk_size].strip()
            if len(part) < self.min_chars:
                continue
            chunks.append(
                RawChunk(
                    lab.teacher,
                    lab.lab_order,
                    len(chunks),
                    lab.start_page,
                    lab.end_page,
                    part,
                    "fixed_chars",
                )
            )
        return chunks


class SentenceWindowChunker:
    def __init__(self, size: int, overlap: int, min_chars: int):
        if overlap >= size:
            raise ValueError("sentence_overlap must be smaller than sentences_per_chunk")
        self.size = size
        self.overlap = overlap
        self.min_chars = min_chars

    def split(self, lab: LaboratoryDocument) -> list[RawChunk]:
        sentences: list[str] = []
        for paragraph in lab.paragraphs:
            sentences.extend(sentence_split(paragraph.text))
        step = self.size - self.overlap
        chunks: list[RawChunk] = []
        for start in range(0, len(sentences), step):
            text = "".join(sentences[start : start + self.size]).strip()
            if len(text) < self.min_chars:
                continue
            chunks.append(
                RawChunk(
                    lab.teacher,
                    lab.lab_order,
                    len(chunks),
                    lab.start_page,
                    lab.end_page,
                    text,
                    "sentence_window",
                )
            )
        return chunks


def create_chunker(config: dict) -> Chunker:
    method = config.get("method", "paragraph")
    min_chars = int(config.get("min_chars", 40))
    max_chars = int(config.get("max_chars", 600))
    if method == "paragraph":
        return ParagraphChunker(min_chars, max_chars)
    if method == "fixed_chars":
        return FixedCharacterChunker(max_chars, int(config.get("overlap_chars", 0)), min_chars)
    if method == "sentence_window":
        return SentenceWindowChunker(
            int(config.get("sentences_per_chunk", 3)),
            int(config.get("sentence_overlap", 1)),
            min_chars,
        )
    raise ValueError(f"Unsupported chunk method: {method}")
