"""Staging loader from raw Olist CSV files into SQLite."""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

import pandas as pd

from src.config import (
    DEFAULT_DB_PATH,
    DEFAULT_RAW_DIR,
    EXPECTED_OLIST_FILES,
    resolve_csv_path,
)


def load_raw_to_sqlite(
    raw_dir: Path,
    db_path: Path,
    tables: list[str] | None = None,
) -> dict[str, int]:
    """Load available expected Olist CSVs into SQLite `stg_*` staging tables."""
    raw_path = Path(raw_dir)
    db_file = Path(db_path)

    selected_names = tables if tables is not None else list(EXPECTED_OLIST_FILES.keys())
    unknown = [name for name in selected_names if name not in EXPECTED_OLIST_FILES]
    if unknown:
        raise ValueError(f"Unknown staging table name(s): {', '.join(unknown)}")

    available: list[tuple[str, Path]] = []
    for table_name in selected_names:
        csv_path = resolve_csv_path(raw_path, EXPECTED_OLIST_FILES[table_name].filename)
        if csv_path is not None:
            available.append((table_name, csv_path))

    if not available:
        raise FileNotFoundError(
            f"No expected Olist CSV files found in {raw_path}. "
            "See data/raw/README.md for download instructions."
        )

    db_file.parent.mkdir(parents=True, exist_ok=True)
    loaded_counts: dict[str, int] = {}

    conn = sqlite3.connect(db_file)
    try:
        for table_name, csv_path in available:
            df = pd.read_csv(csv_path, low_memory=False)
            df.to_sql(table_name, conn, if_exists="replace", index=False)
            loaded_counts[table_name] = int(len(df))
        conn.commit()
    finally:
        conn.close()

    return loaded_counts


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for loading raw Olist CSVs into SQLite staging tables."""
    parser = argparse.ArgumentParser(description="Load raw Olist CSVs into SQLite staging tables.")
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=DEFAULT_RAW_DIR,
        help="Directory containing raw Olist CSV files.",
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Target SQLite database path.",
    )
    parser.add_argument(
        "--tables",
        nargs="*",
        default=None,
        help="Optional subset of staging table names (e.g., stg_orders stg_customers).",
    )
    args = parser.parse_args(argv)

    try:
        counts = load_raw_to_sqlite(args.raw_dir, args.db_path, tables=args.tables)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Loaded {len(counts)} staging table(s) into {args.db_path}:")
    for table_name, row_count in counts.items():
        print(f"  - {table_name}: {row_count:,} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
