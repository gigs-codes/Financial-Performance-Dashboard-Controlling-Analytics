"""Command-line pipeline for TRITA.

Usage:
    python -m trita.cli --reports data/reports --out output \
        --synonyms config/synonyms.json --top-k 100 --langs de fr es

Runs ingest -> extract -> standardize -> glossary and prints a summary.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .extract import extract_terms
from .glossary import DEFAULT_TARGET_LANGS, generate_all
from .ingest import load_reports
from .standardize import load_synonyms, standardize


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="trita",
        description="Technical Report Intelligence & Terminology Assistant",
    )
    p.add_argument("--reports", default="data/reports", help="Directory of *.txt reports")
    p.add_argument("--out", default="output", help="Output directory for glossaries")
    p.add_argument("--synonyms", default="config/synonyms.json", help="Synonym map JSON")
    p.add_argument("--min-freq", type=int, default=1, help="Minimum term frequency")
    p.add_argument("--max-ngram", type=int, default=3, help="Max words per term")
    p.add_argument("--top-k", type=int, default=None, help="Keep only top-K terms by score")
    p.add_argument("--langs", nargs="*", default=list(DEFAULT_TARGET_LANGS), help="Target langs")
    p.add_argument("--version", action="version", version=f"trita {__version__}")
    return p


def run(args: argparse.Namespace) -> int:
    reports = load_reports(args.reports)
    if not reports:
        print(f"No reports found in {args.reports}", file=sys.stderr)
        return 1
    print(f"Loaded {len(reports)} report(s) from {args.reports}")

    texts = [r.body for r in reports]
    candidates = extract_terms(
        texts, min_freq=args.min_freq, max_ngram=args.max_ngram, top_k=args.top_k
    )
    print(f"Extracted {len(candidates)} candidate term(s)")

    synonyms = load_synonyms(args.synonyms)
    if synonyms:
        print(f"Loaded {len(synonyms)} synonym mapping(s) from {args.synonyms}")

    terms = standardize(candidates, synonyms=synonyms)
    print(f"Standardized into {len(terms)} canonical term(s)")

    paths = generate_all(terms, args.out, target_langs=args.langs)
    print("Wrote glossary files:")
    for path in paths:
        print(f"  - {path}")

    print("\nTop terms:")
    for t in terms[:10]:
        extra = " [acronym]" if t.is_acronym else ""
        print(f"  {t.canonical:35s} freq={t.frequency:<3d} score={t.score}{extra}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
