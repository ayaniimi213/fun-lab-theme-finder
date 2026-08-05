from __future__ import annotations

import argparse
import shutil
import tempfile
import zipfile
from pathlib import Path


EXCLUDED_DIRS = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ipynb_checkpoints",
}


def ignore_entry(path: Path) -> bool:
    if any(part in EXCLUDED_DIRS for part in path.parts):
        return True
    if path.suffix.lower() == ".pdf":
        return True
    if path.suffix.lower() in {".pyc", ".pyo"}:
        return True
    return False


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", default=".")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    project = Path(args.project).resolve()
    output = Path(args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as temp_dir:
        export_root = Path(temp_dir) / project.name
        for source in project.rglob("*"):
            relative = source.relative_to(project)
            if ignore_entry(relative):
                continue
            destination = export_root / relative
            if source.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)

        if output.exists():
            output.unlink()
        shutil.make_archive(
            str(output.with_suffix("")),
            "zip",
            root_dir=export_root.parent,
            base_dir=export_root.name,
        )

    with zipfile.ZipFile(output) as archive:
        pdf_entries = [
            name for name in archive.namelist()
            if name.lower().endswith(".pdf")
        ]
        if pdf_entries:
            output.unlink(missing_ok=True)
            raise RuntimeError(
                "PDFがZIPに含まれています: " + ", ".join(pdf_entries)
            )
        print(f"Created: {output}")
        print(f"Archive entries: {len(archive.namelist())}")
        print("PDF entries: 0")


if __name__ == "__main__":
    main()
