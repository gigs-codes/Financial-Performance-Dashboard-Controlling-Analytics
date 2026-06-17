#!/usr/bin/env bash
# Convenience launcher: runs the full pipeline on the bundled sample data.
set -euo pipefail
cd "$(dirname "$0")"
PYTHONPATH=src python -m trita.cli \
  --reports data/reports \
  --out output \
  --synonyms config/synonyms.json \
  --langs de fr es
