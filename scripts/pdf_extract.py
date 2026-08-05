from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import fitz

from text_processing import (
    looks_incomplete,
    preserve_bullets,
    sanitize_control_characters,
    smart_join,
)


@dataclass(slots=True)
class Line:
    text: str
    x0: float
    y0: float
    y1: float
    max_font_size: float
    fonts: tuple[str, ...]

    @property
    def is_gothic(self) -> bool:
        return any("Gothic" in font or "Sans" in font for font in self.fonts)


@dataclass(slots=True)
class Paragraph:
    text: str
    start_page: int
    end_page: int
    kind: str


@dataclass(slots=True)
class LaboratoryDocument:
    teacher: str
    lab_order: int
    start_page: int
    end_page: int
    paragraphs: list[Paragraph] = field(default_factory=list)


def _page_lines(page: fitz.Page, cfg: dict[str, Any]) -> list[Line]:
    lines: list[Line] = []
    bottom_ratio = float(cfg.get("page_number_bottom_ratio", 0.88))
    for block in page.get_text("dict")["blocks"]:
        if "lines" not in block:
            continue
        for raw_line in block["lines"]:
            spans = raw_line["spans"]
            text = sanitize_control_characters(
                "".join(span["text"] for span in spans)
            ).strip()
            if not text:
                continue
            x0 = min(span["bbox"][0] for span in spans)
            y0 = min(span["bbox"][1] for span in spans)
            y1 = max(span["bbox"][3] for span in spans)
            max_size = max(span["size"] for span in spans)
            fonts = tuple(dict.fromkeys(span["font"] for span in spans))
            if (
                cfg.get("remove_page_numbers", True)
                and y0 > page.rect.height * bottom_ratio
                and re.fullmatch(r"\d+", text)
            ):
                continue
            lines.append(Line(text, x0, y0, y1, max_size, fonts))
    lines.sort(key=lambda item: (round(item.y0, 1), item.x0))
    return lines


def _is_lab_heading(line: Line, page_number: int, cfg: dict[str, Any]) -> bool:
    boundary = cfg["document"]["boundary"]
    if page_number <= int(boundary.get("exclude_first_pages", 1)):
        return False
    return (
        line.y0 <= float(boundary.get("max_heading_y", 180))
        and line.max_font_size >= float(boundary.get("min_heading_font_size", 12.0))
    )


def _line_kind(line: Line, is_lab_heading: bool = False) -> str:
    if is_lab_heading:
        return "lab_heading"
    if line.text.startswith(tuple("●•◦▪▫■□◆◇・")):
        return "bullet"
    if line.is_gothic:
        return "heading"
    return "body"


def _group_page_paragraphs(
    lines: list[Line], page_number: int, cfg: dict[str, Any], first_is_lab_heading: bool
) -> list[Paragraph]:
    if not lines:
        return []
    threshold = float(cfg["preprocessing"].get("paragraph_gap_points", 10.0))
    groups: list[tuple[str, str]] = []
    current_text = ""
    current_kind = "body"
    previous: Line | None = None

    for index, line in enumerate(lines):
        kind = _line_kind(line, first_is_lab_heading and index == 0)
        gap = line.y0 - previous.y1 if previous else 999.0
        starts_new = (
            previous is None
            or gap > threshold
            or kind in {"lab_heading", "heading", "bullet"}
            or current_kind in {"lab_heading", "heading"}
        )
        if starts_new:
            if current_text:
                groups.append((current_text, current_kind))
            current_text = line.text
            current_kind = kind
        else:
            current_text = smart_join(current_text, line.text)
        previous = line

    if current_text:
        groups.append((current_text, current_kind))

    paragraphs: list[Paragraph] = []
    for text, kind in groups:
        if cfg["preprocessing"].get("normalize_spaces", True):
            text = re.sub(r"[ \t]+", " ", text).strip()
        if cfg["preprocessing"].get("preserve_bullets", True):
            text = preserve_bullets(text)
        paragraphs.append(Paragraph(text, page_number, page_number, kind))
    return paragraphs


def extract_laboratories(pdf_path: Path, config: dict[str, Any]) -> list[LaboratoryDocument]:
    doc = fitz.open(pdf_path)
    labs: list[LaboratoryDocument] = []
    current: LaboratoryDocument | None = None

    for page_index, page in enumerate(doc):
        page_number = page_index + 1
        lines = _page_lines(page, config["preprocessing"])
        if not lines:
            continue
        new_lab = _is_lab_heading(lines[0], page_number, config)
        paragraphs = _group_page_paragraphs(lines, page_number, config, new_lab)

        if new_lab:
            if current is not None:
                labs.append(current)
            teacher = paragraphs[0].text.strip()
            current = LaboratoryDocument(
                teacher=teacher,
                lab_order=len(labs),
                start_page=page_number,
                end_page=page_number,
                paragraphs=[],
            )
        if current is None:
            # Cover pages before the first teacher heading are intentionally ignored.
            continue

        current.end_page = page_number
        if (
            config["preprocessing"].get("join_across_pages", True)
            and current.paragraphs
            and paragraphs
            and not new_lab
            and current.paragraphs[-1].kind in {"body", "bullet"}
            and paragraphs[0].kind == "body"
            and looks_incomplete(current.paragraphs[-1].text)
        ):
            previous = current.paragraphs[-1]
            previous.text = smart_join(previous.text, paragraphs[0].text)
            previous.end_page = page_number
            paragraphs = paragraphs[1:]
        current.paragraphs.extend(paragraphs)

    if current is not None:
        labs.append(current)
    doc.close()
    return labs


def laboratories_as_dicts(labs: list[LaboratoryDocument]) -> list[dict[str, Any]]:
    return [asdict(lab) for lab in labs]
