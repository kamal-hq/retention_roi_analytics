"""Raw CSV quality inspector for Olist Phase 1 audit."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import (
    DEFAULT_AUDIT_MD_PATH,
    DEFAULT_RAW_DIR,
    EXPECTED_OLIST_FILES,
    resolve_csv_path,
)


def _inspect_single_table(
    csv_path: Path,
    key_columns: tuple[str, ...],
    table_name: str,
) -> dict[str, Any]:
    """Read a single CSV and extract row, null, duplicate, and order summary stats."""
    df = pd.read_csv(csv_path, low_memory=False)
    null_counts = {str(col): int(cnt) for col, cnt in df.isna().sum().items()}

    if key_columns and all(col in df.columns for col in key_columns):
        duplicate_key_rows = int(df.duplicated(subset=list(key_columns)).sum())
    else:
        duplicate_key_rows = None

    info: dict[str, Any] = {
        "exists": True,
        "filename": csv_path.name,
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "columns": [str(col) for col in df.columns],
        "key_columns": list(key_columns),
        "duplicate_key_rows": duplicate_key_rows,
        "null_counts": null_counts,
    }

    if table_name == "stg_orders":
        if "order_status" in df.columns:
            status_counts = df["order_status"].fillna("<NULL>").value_counts()
            info["order_status_counts"] = {str(k): int(v) for k, v in status_counts.items()}
        if "order_purchase_timestamp" in df.columns:
            non_null_ts = df["order_purchase_timestamp"].dropna().astype(str)
            if not non_null_ts.empty:
                info["purchase_timestamp_min"] = str(non_null_ts.min())
                info["purchase_timestamp_max"] = str(non_null_ts.max())
            else:
                info["purchase_timestamp_min"] = None
                info["purchase_timestamp_max"] = None

    return info


def inspect_raw_dir(raw_dir: Path) -> dict[str, Any]:
    """Inspect a raw data directory for expected Olist CSV files and quality metrics."""
    raw_path = Path(raw_dir)
    tables: dict[str, dict[str, Any]] = {}
    missing_files: list[str] = []
    present_count = 0

    for table_name, spec in EXPECTED_OLIST_FILES.items():
        csv_path = resolve_csv_path(raw_path, spec.filename)
        if csv_path is None:
            missing_files.append(spec.filename)
            tables[table_name] = {
                "exists": False,
                "filename": spec.filename,
                "key_columns": list(spec.key_columns),
            }
            continue

        present_count += 1
        tables[table_name] = _inspect_single_table(csv_path, spec.key_columns, table_name)

    return {
        "raw_dir": str(raw_path),
        "expected_count": len(EXPECTED_OLIST_FILES),
        "present_count": present_count,
        "missing_files": missing_files,
        "tables": tables,
    }


def render_audit_markdown(report: dict[str, Any]) -> str:
    """Render an inspection report dictionary into a Markdown summary."""
    lines = [
        "# Raw Dataset Audit Summary",
        "",
        f"- **Raw Directory:** `{report['raw_dir']}`",
        f"- **Files Found:** {report['present_count']} / {report['expected_count']}",
        "",
        "## Table Overview",
        "",
        "| Staging Table | Filename | Status | Rows | Columns | Duplicate Key Rows | Total Null Cells |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: |",
    ]

    for table_name, info in report["tables"].items():
        if not info["exists"]:
            lines.append(
                f"| `{table_name}` | `{info['filename']}` | Missing | — | — | — | — |"
            )
            continue

        dup_str = str(info["duplicate_key_rows"]) if info["duplicate_key_rows"] is not None else "N/A"
        total_nulls = sum(info["null_counts"].values())
        lines.append(
            f"| `{table_name}` | `{info['filename']}` | Found | {info['row_count']:,} "
            f"| {info['column_count']} | {dup_str} | {total_nulls:,} |"
        )

    orders_info = report["tables"].get("stg_orders", {})
    if orders_info.get("exists"):
        lines.extend(["", "## Orders Summary (`stg_orders`)", ""])
        if "purchase_timestamp_min" in orders_info:
            lines.append(
                f"- **Purchase Timestamp Range:** `{orders_info['purchase_timestamp_min']}` "
                f"to `{orders_info['purchase_timestamp_max']}`"
            )
        if "order_status_counts" in orders_info:
            lines.extend(["", "| `order_status` | Count |", "| --- | ---: |"])
            for status, count in orders_info["order_status_counts"].items():
                lines.append(f"| `{status}` | {count:,} |")

    tables_with_nulls = [
        (name, info)
        for name, info in report["tables"].items()
        if info.get("exists") and any(v > 0 for v in info["null_counts"].values())
    ]
    if tables_with_nulls:
        lines.extend(["", "## Columns With Null Values", ""])
        for table_name, info in tables_with_nulls:
            non_zero = ", ".join(
                f"`{col}` ({cnt:,})" for col, cnt in info["null_counts"].items() if cnt > 0
            )
            lines.append(f"- **`{table_name}`:** {non_zero}")

    if report["missing_files"]:
        lines.extend(["", "## Missing Expected Files", ""])
        for fname in report["missing_files"]:
            lines.append(f"- `{fname}`")

    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for inspecting raw Olist CSV files."""
    parser = argparse.ArgumentParser(description="Inspect raw Olist CSV files for Phase 1 audit.")
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=DEFAULT_RAW_DIR,
        help="Directory containing raw Olist CSV files.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_AUDIT_MD_PATH,
        help="Path to write Markdown summary when at least one CSV is found.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with code 1 if any expected Olist CSV is missing.",
    )
    args = parser.parse_args(argv)

    report = inspect_raw_dir(args.raw_dir)
    markdown = render_audit_markdown(report)
    print(markdown)

    if report["present_count"] > 0:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(markdown, encoding="utf-8")
        print(f"Wrote audit summary to {args.out}")
    else:
        print(
            "No expected Olist CSV files found yet. Download the dataset into "
            f"{args.raw_dir} (see data/raw/README.md) and re-run `python -m src.audit`."
        )

    if args.strict and report["missing_files"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
