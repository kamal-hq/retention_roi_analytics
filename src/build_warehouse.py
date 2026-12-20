"""Idempotent SQLite star-schema builder executing sql/schema/*.sql."""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

from src.config import (
    DEFAULT_DB_PATH,
    DEFAULT_SCHEMA_DIR,
    STAR_SCHEMA_TABLES,
    validate_sql_identifier,
)

REQUIRED_STAGING_TABLES: tuple[str, ...] = (
    "stg_customers",
    "stg_orders",
    "stg_order_items",
    "stg_order_payments",
    "stg_order_reviews",
    "stg_products",
    "stg_sellers",
    "stg_category_translation",
)


def build_star_schema(
    db_path: Path,
    schema_dir: Path = DEFAULT_SCHEMA_DIR,
) -> dict[str, int]:
    """Drop and rebuild star-schema tables from SQL scripts, verifying foreign keys."""
    db_file = Path(db_path)
    sql_dir = Path(schema_dir)

    if not db_file.is_file():
        raise FileNotFoundError(
            f"SQLite database not found at {db_file}. Run `python -m src.load_raw` first."
        )
    if not sql_dir.is_dir():
        raise FileNotFoundError(f"Schema directory not found at {sql_dir}.")

    sql_files = sorted(sql_dir.glob("*.sql"))
    if not sql_files:
        raise FileNotFoundError(f"No .sql schema files found in {sql_dir}.")

    conn = sqlite3.connect(db_file)
    try:
        existing = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        missing_stg = [t for t in REQUIRED_STAGING_TABLES if t not in existing]
        if missing_stg:
            raise RuntimeError(
                f"Missing required staging table(s): {', '.join(missing_stg)}. "
                "Run `python -m src.load_raw` first."
            )

        conn.execute("PRAGMA foreign_keys = ON;")
        for table_name in reversed(STAR_SCHEMA_TABLES):
            conn.execute(f"DROP TABLE IF EXISTS {validate_sql_identifier(table_name)};")
        conn.commit()

        for sql_file in sql_files:
            script = sql_file.read_text(encoding="utf-8")
            conn.executescript(script)

        fk_violations = conn.execute("PRAGMA foreign_key_check;").fetchall()
        if fk_violations:
            raise RuntimeError(
                f"Foreign key check failed with {len(fk_violations)} violation(s): "
                f"{fk_violations[:5]}"
            )

        counts: dict[str, int] = {}
        for table_name in STAR_SCHEMA_TABLES:
            counts[table_name] = int(
                conn.execute(f"SELECT COUNT(*) FROM {validate_sql_identifier(table_name)}").fetchone()[0]
            )
        conn.commit()
    finally:
        conn.close()

    return counts


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint to build the SQLite star schema."""
    parser = argparse.ArgumentParser(description="Build SQLite star schema from staging tables.")
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to SQLite database containing stg_* tables.",
    )
    parser.add_argument(
        "--schema-dir",
        type=Path,
        default=DEFAULT_SCHEMA_DIR,
        help="Directory containing ordered *.sql star-schema scripts.",
    )
    args = parser.parse_args(argv)

    try:
        counts = build_star_schema(args.db_path, args.schema_dir)
    except (FileNotFoundError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Built star schema in {args.db_path}:")
    for table_name, row_count in counts.items():
        print(f"  - {table_name}: {row_count:,} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
