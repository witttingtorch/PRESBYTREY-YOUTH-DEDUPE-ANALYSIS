#!/usr/bin/env python3
# dedupe.py (improved tolerant column matching & trimming)

import argparse
import os
import pandas as pd
from rapidfuzz import fuzz

SUPPORTED_EXT = ('.csv', '.xlsx', '.xls', '.json')

def normalize_col_name(name: str) -> str:
    # Lowercase, strip, replace spaces and common punctuation with underscore
    return (
        str(name)
        .strip()
        .lower()
        .replace(" ", "_")
        .replace("-", "_")
        .replace(".", "")
    )

def load_file(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == '.csv':
        return pd.read_csv(path, dtype=str, keep_default_na=False)
    elif ext in ('.xlsx', '.xls'):
        return pd.read_excel(path, dtype=str)
    elif ext == '.json':
        return pd.read_json(path, dtype=str)
    else:
        raise ValueError(f'Unsupported file type: {ext}')

def save_file(df, original_path, out_dir):
    base = os.path.splitext(os.path.basename(original_path))[0]
    out_path = os.path.join(out_dir, base + '_cleaned.csv')
    df.to_csv(out_path, index=False)
    return out_path

def dedupe_exact(df, subset=None, keep='first'):
    if subset:
        return df.drop_duplicates(subset=subset, keep=keep)
    return df.drop_duplicates(keep=keep)

def dedupe_fuzzy(df, columns, threshold=90):
    key_col = '__dedupe_key__'
    df[key_col] = df[columns].agg(' '.join, axis=1)
    indices = list(df.index)
    to_keep = set()
    visited = set()

    for i in indices:
        if i in visited:
            continue
        visited.add(i)
        to_keep.add(i)
        s = df.at[i, key_col]
        for j in indices:
            if j <= i or j in visited:
                continue
            score = fuzz.token_set_ratio(s, df.at[j, key_col])
            if score >= threshold:
                visited.add(j)
    return df.loc[sorted(to_keep)].drop(columns=[key_col])

def map_requested_columns(df, requested_columns):
    """
    Accepts a list of user-requested column names and attempts to map them to actual df columns
    by normalizing both sides (case/space tolerant). Returns the list of mapped real column names.
    """
    if not requested_columns:
        return None
    # build map: normalized -> actual
    col_map = {normalize_col_name(c): c for c in df.columns}
    mapped = []
    missing = []
    for rc in requested_columns:
        n = normalize_col_name(rc)
        if n in col_map:
            mapped.append(col_map[n])
        else:
            missing.append(rc)
    return mapped, missing

def trim_string_columns(df):
    # Trim whitespace in object/string columns (inplace)
    for c in df.select_dtypes(include=['object']).columns:
        df[c] = df[c].astype(str).str.strip()
    return df

def process_path(path, out_dir, strategy='exact', columns=None, threshold=90):
    if os.path.isdir(path):
        files = [os.path.join(path,f) for f in os.listdir(path) if f.lower().endswith(SUPPORTED_EXT)]
    else:
        files = [path]
    os.makedirs(out_dir, exist_ok=True)
    report_rows = []
    for f in files:
        try:
            df = load_file(f)
        except Exception as e:
            print(f'Failed to load {f}: {e}')
            continue

        # Trim and normalize string columns to remove subtle differences
        df = trim_string_columns(df)

        original_count = len(df)

        # Map columns requested by user (if any) to actual DataFrame columns
        mapped_cols = None
        if columns:
            mapped_cols, missing = map_requested_columns(df, columns)
            if missing:
                print(f"Warning: Could not find requested columns {missing} in file {f}.")
                print(f"Available columns: {list(df.columns)}")
                # decide: treat as fatal or ignore missing columns? We'll abort this file to avoid silent errors
                print("Skipping file due to missing columns.")
                continue

        if strategy == 'exact':
            cleaned = dedupe_exact(df, subset=mapped_cols)
        else:
            if not mapped_cols:
                print('Fuzzy strategy requires --columns argument (and those columns must exist). Skipping file.')
                continue
            cleaned = dedupe_fuzzy(df, columns=mapped_cols, threshold=threshold)

        cleaned_count = len(cleaned)
        out_file = save_file(cleaned, f, out_dir)
        report_rows.append({'file': f, 'original_rows': original_count, 'cleaned_rows': cleaned_count, 'output': out_file})
        print(f'Processed {f}: {original_count} -> {cleaned_count} -> saved to {out_file}')

    report_df = pd.DataFrame(report_rows)
    if not report_df.empty:
        report_df.to_csv(os.path.join(out_dir, 'dedupe_report.csv'), index=False)
        print('Report saved to', os.path.join(out_dir, 'dedupe_report.csv'))

def main():
    p = argparse.ArgumentParser(description='Remove duplicate rows from files (CSV/XLSX/JSON).')
    p.add_argument('--input', '-i', required=True, help='Input file or directory')
    p.add_argument('--output', '-o', required=True, help='Output directory to save cleaned files')
    p.add_argument('--strategy', choices=['exact','fuzzy'], default='exact', help='Deduplication strategy')
    p.add_argument('--columns', '-c', nargs='+', help='Columns to consider for deduplication (for fuzzy or subset exact)')
    p.add_argument('--threshold', '-t', type=int, default=90, help='Fuzzy match threshold (0-100)')
    args = p.parse_args()
    cols = args.columns if args.columns else None
    process_path(args.input, args.output, args.strategy, cols, args.threshold)

if __name__ == '__main__':
    main()
