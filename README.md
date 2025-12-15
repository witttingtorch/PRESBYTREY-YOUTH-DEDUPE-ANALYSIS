# VS Code - Duplicate Data Cleaner

This project provides a ready-to-use Python tool to detect and remove duplicate rows from CSV, Excel (.xlsx) and JSON files.
It includes a simple CLI and optional fuzzy duplicate detection (uses `rapidfuzz`).

## Features
- Exact duplicate removal (using Pandas `drop_duplicates`)
- Fuzzy duplicate detection on specified columns (uses `rapidfuzz`)
- Processes a single file or all files in a folder
- Outputs cleaned files into an output directory, and optional report CSV

## Quick start (recommended from a Python venv)
```bash
python -m venv .venv
source .venv/bin/activate   # mac/linux
.venv\Scripts\activate    # windows cmd
pip install -r requirements.txt

# Example: exact dedupe a single CSV
python dedupe.py --input sample_data/duplicates.csv --output cleaned --strategy exact

# Example: fuzzy dedupe on `name` column with 90% threshold
python dedupe.py --input sample_data/duplicates.csv --output cleaned --strategy fuzzy --columns name --threshold 90
```

## Files in this project
- `dedupe.py` — main script
- `requirements.txt` — Python deps (pandas, openpyxl, rapidfuzz)
- `.vscode/` — VS Code recommended settings & launch config
- `sample_data/duplicates.csv` — small sample dataset with duplicates
- `README.md` — this file

