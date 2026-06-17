"""Generate translation-ready terminology glossaries.

Outputs three formats from a list of standardized terms:
* CSV  — spreadsheet / translation-memory import.
* JSON — structured machine-readable export.
* Markdown — human-readable review document.

Each entry carries the canonical term, observed variants, a frequency
count, and empty target-language columns ready for a translator to fill,
which is what supports translation consistency across documents.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import List, Sequence

from .standardize import StandardTerm

DEFAULT_TARGET_LANGS = ("de", "fr", "es")


def write_csv(
    terms: List[StandardTerm],
    path: str | Path,
    target_langs: Sequence[str] = DEFAULT_TARGET_LANGS,
) -> Path:
    path = Path(path)
    header = ["canonical_term", "variants", "frequency", "is_acronym"]
    header += [f"target_{lang}" for lang in target_langs]
    header += ["notes"]
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        for t in terms:
            row = [
                t.canonical,
                "; ".join(t.variants),
                t.frequency,
                "yes" if t.is_acronym else "no",
            ]
            row += ["" for _ in target_langs]
            row += [""]
            writer.writerow(row)
    return path


def write_json(
    terms: List[StandardTerm],
    path: str | Path,
    target_langs: Sequence[str] = DEFAULT_TARGET_LANGS,
) -> Path:
    path = Path(path)
    payload = {
        "glossary_version": 1,
        "target_languages": list(target_langs),
        "entry_count": len(terms),
        "entries": [
            {
                "canonical_term": t.canonical,
                "variants": t.variants,
                "frequency": t.frequency,
                "is_acronym": t.is_acronym,
                "translations": {lang: "" for lang in target_langs},
                "notes": "",
            }
            for t in terms
        ],
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def write_markdown(terms: List[StandardTerm], path: str | Path) -> Path:
    path = Path(path)
    lines = [
        "# Terminology Glossary",
        "",
        f"Total standardized terms: **{len(terms)}**",
        "",
        "| # | Canonical Term | Variants | Freq | Acronym |",
        "|---|----------------|----------|------|---------|",
    ]
    for i, t in enumerate(terms, 1):
        variants = ", ".join(v for v in t.variants if v != t.canonical) or "—"
        lines.append(
            f"| {i} | {t.canonical} | {variants} | {t.frequency} | "
            f"{'✓' if t.is_acronym else ''} |"
        )
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def generate_all(
    terms: List[StandardTerm],
    out_dir: str | Path,
    stem: str = "glossary",
    target_langs: Sequence[str] = DEFAULT_TARGET_LANGS,
) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    return [
        write_csv(terms, out_dir / f"{stem}.csv", target_langs),
        write_json(terms, out_dir / f"{stem}.json", target_langs),
        write_markdown(terms, out_dir / f"{stem}.md"),
    ]
