# Technical Report Intelligence & Terminology Assistant (TRITA)

An offline, dependency-light system for processing technical **field service
reports**: it extracts technical terminology, standardizes vocabulary against
a controlled term base, and generates translation-ready **terminology
glossaries** to support translation consistency and technical-documentation
workflows.

The core pipeline uses only the Python standard library, so it runs anywhere
with Python 3.8+ — no model downloads or network access required.

## Pipeline

```
reports (*.txt) → ingest → extract → standardize → glossary (CSV / JSON / MD)
```

1. **Ingest** (`trita.ingest`) — loads `*.txt` reports and parses common
   field-service headers (Report ID, Equipment, Technician, Date…).
2. **Extract** (`trita.extract`) — pulls candidate 1–3 word technical terms,
   scoring them by frequency, acronym detection, and technical-suffix
   heuristics while filtering stopwords.
3. **Standardize** (`trita.standardize`) — collapses spelling/abbreviation
   variants (`hyd pump`, `hyd. pump`, `HYDR PUMP` → `hydraulic pump`) using an
   explicit synonym map plus fuzzy near-duplicate merging.
4. **Glossary** (`trita.glossary`) — writes `glossary.csv`, `glossary.json`,
   and `glossary.md` with empty target-language columns ready for translators.

## Quick start

```bash
# Run on the bundled sample reports
./run.sh
# or explicitly:
PYTHONPATH=src python -m trita.cli --reports data/reports --out output \
    --synonyms config/synonyms.json --langs de fr es
```

Outputs land in `output/`.

## Options

| Flag | Default | Description |
|------|---------|-------------|
| `--reports` | `data/reports` | Directory of `*.txt` reports |
| `--out` | `output` | Output directory |
| `--synonyms` | `config/synonyms.json` | Variant → canonical map |
| `--min-freq` | `1` | Minimum term frequency |
| `--max-ngram` | `3` | Max words per candidate term |
| `--top-k` | (all) | Keep only the top-K terms by score |
| `--langs` | `de fr es` | Target-language columns in the glossary |

## Customizing standardization

Edit `config/synonyms.json` — a flat `{ "variant": "canonical" }` map. Keys are
matched case-insensitively and punctuation-insensitively. Anything not covered
by the map is still merged automatically when two terms are ≥ 90% similar.

## Project layout

```
src/trita/      ingest.py  extract.py  standardize.py  glossary.py  cli.py
config/         synonyms.json
data/reports/   report_001.txt … report_005.txt   (sample field reports)
tests/          test_pipeline.py
output/         generated glossaries (created on run)
```

## Tests

```bash
pip install pytest
PYTHONPATH=src python -m pytest -q
```

## License

MIT
