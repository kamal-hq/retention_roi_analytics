"""Automated staging-to-star-schema reconciliation and spot-check verifier."""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path
from typing import Any

from src.config import DEFAULT_DB_PATH, DEFAULT_RECONCILE_MD_PATH, STAR_SCHEMA_TABLES


def _scalar(conn: sqlite3.Connection, sql: str, params: tuple[Any, ...] = ()) -> float | int:
    val = conn.execute(sql, params).fetchone()[0]
    return 0 if val is None else val


def _make_check(
    name: str,
    expected: int | float,
    actual: int | float,
    tolerance: float = 0.0,
) -> dict[str, Any]:
    delta = round(float(actual) - float(expected), 4)
    passed = abs(delta) <= tolerance
    return {
        "name": name,
        "expected": expected,
        "actual": actual,
        "delta": delta,
        "tolerance": tolerance,
        "passed": passed,
    }


def _spot_check_order(conn: sqlite3.Connection, label: str, order_id: str) -> dict[str, Any]:
    raw_items = conn.execute(
        """
        SELECT COUNT(*), ROUND(COALESCE(SUM(price), 0.0), 2), ROUND(COALESCE(SUM(freight_value), 0.0), 2)
        FROM stg_order_items
        WHERE order_id = ?
        """,
        (order_id,),
    ).fetchone()
    raw_pay = conn.execute(
        "SELECT ROUND(COALESCE(SUM(payment_value), 0.0), 2) FROM stg_order_payments WHERE order_id = ?",
        (order_id,),
    ).fetchone()
    raw_rev = conn.execute(
        """
        SELECT CAST(review_score AS INTEGER)
        FROM stg_order_reviews
        WHERE order_id = ?
        ORDER BY COALESCE(review_answer_timestamp, '') DESC,
                 COALESCE(review_creation_date, '') DESC,
                 review_id DESC
        LIMIT 1
        """,
        (order_id,),
    ).fetchone()
    fact_row = conn.execute(
        """
        SELECT item_count, items_revenue_brl, freight_value_brl, payment_value_brl, review_score
        FROM fact_orders
        WHERE order_id = ?
        """,
        (order_id,),
    ).fetchone()

    raw_item_cnt = int(raw_items[0])
    raw_price = float(raw_items[1])
    raw_freight = float(raw_items[2])
    raw_payment = float(raw_pay[0])
    raw_score = int(raw_rev[0]) if raw_rev is not None else None

    fact_item_cnt = int(fact_row[0])
    fact_price = float(fact_row[1])
    fact_freight = float(fact_row[2])
    fact_payment = float(fact_row[3])
    fact_score = int(fact_row[4]) if fact_row[4] is not None else None

    match = (
        raw_item_cnt == fact_item_cnt
        and abs(raw_price - fact_price) <= 0.01
        and abs(raw_freight - fact_freight) <= 0.01
        and abs(raw_payment - fact_payment) <= 0.01
        and raw_score == fact_score
    )
    return {
        "label": label,
        "order_id": order_id,
        "raw_item_count": raw_item_cnt,
        "fact_item_count": fact_item_cnt,
        "raw_items_price_brl": raw_price,
        "fact_items_revenue_brl": fact_price,
        "raw_freight_brl": raw_freight,
        "fact_freight_brl": fact_freight,
        "raw_payment_brl": raw_payment,
        "fact_payment_brl": fact_payment,
        "raw_latest_review": raw_score,
        "fact_review_score": fact_score,
        "match": match,
    }


def run_reconciliation(db_path: Path) -> dict[str, Any]:
    """Verify star-schema totals, integrity, and 3 spot-checked orders against staging."""
    db_file = Path(db_path)
    if not db_file.is_file():
        raise FileNotFoundError(f"SQLite database not found at {db_file}.")

    conn = sqlite3.connect(db_file)
    try:
        existing = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        missing = [t for t in STAR_SCHEMA_TABLES if t not in existing]
        if missing:
            raise RuntimeError(
                f"Missing star-schema table(s): {', '.join(missing)}. "
                "Run `python -m src.build_warehouse` first."
            )

        checks: list[dict[str, Any]] = [
            _make_check(
                "all_orders_count",
                int(_scalar(conn, "SELECT COUNT(*) FROM stg_orders")),
                int(_scalar(conn, "SELECT COUNT(*) FROM fact_orders")),
            ),
            _make_check(
                "delivered_orders_count",
                int(_scalar(conn, "SELECT COUNT(*) FROM stg_orders WHERE order_status = 'delivered'")),
                int(_scalar(conn, "SELECT COUNT(*) FROM fact_orders WHERE order_status = 'delivered'")),
            ),
            _make_check(
                "all_unique_customers",
                int(_scalar(conn, "SELECT COUNT(DISTINCT customer_unique_id) FROM stg_customers")),
                int(_scalar(conn, "SELECT COUNT(*) FROM dim_customer")),
            ),
            _make_check(
                "delivered_unique_customers",
                int(
                    _scalar(
                        conn,
                        """
                        SELECT COUNT(DISTINCT c.customer_unique_id)
                        FROM stg_orders o
                        JOIN stg_customers c ON o.customer_id = c.customer_id
                        WHERE o.order_status = 'delivered'
                        """,
                    )
                ),
                int(_scalar(conn, "SELECT COUNT(*) FROM dim_customer WHERE total_orders_delivered >= 1")),
            ),
            _make_check(
                "delivered_repeat_customers",
                int(
                    _scalar(
                        conn,
                        """
                        SELECT COUNT(*) FROM (
                            SELECT c.customer_unique_id
                            FROM stg_orders o
                            JOIN stg_customers c ON o.customer_id = c.customer_id
                            WHERE o.order_status = 'delivered'
                            GROUP BY c.customer_unique_id
                            HAVING COUNT(DISTINCT o.order_id) >= 2
                        )
                        """,
                    )
                ),
                int(_scalar(conn, "SELECT COUNT(*) FROM dim_customer WHERE is_repeat_delivered = 1")),
            ),
            _make_check(
                "all_items_count",
                int(_scalar(conn, "SELECT COUNT(*) FROM stg_order_items")),
                int(_scalar(conn, "SELECT COUNT(*) FROM fact_items")),
            ),
            _make_check(
                "delivered_items_count",
                int(
                    _scalar(
                        conn,
                        """
                        SELECT COUNT(*)
                        FROM stg_order_items i
                        JOIN stg_orders o ON i.order_id = o.order_id
                        WHERE o.order_status = 'delivered'
                        """,
                    )
                ),
                int(_scalar(conn, "SELECT COUNT(*) FROM fact_items WHERE order_status = 'delivered'")),
            ),
            _make_check(
                "all_item_revenue_fact_items_brl",
                round(float(_scalar(conn, "SELECT SUM(price) FROM stg_order_items")), 2),
                round(float(_scalar(conn, "SELECT SUM(price_brl) FROM fact_items")), 2),
                tolerance=0.01,
            ),
            _make_check(
                "all_item_revenue_fact_orders_brl",
                round(float(_scalar(conn, "SELECT SUM(price) FROM stg_order_items")), 2),
                round(float(_scalar(conn, "SELECT SUM(items_revenue_brl) FROM fact_orders")), 2),
                tolerance=0.01,
            ),
            _make_check(
                "delivered_item_revenue_fact_items_brl",
                round(
                    float(
                        _scalar(
                            conn,
                            """
                            SELECT SUM(i.price)
                            FROM stg_order_items i
                            JOIN stg_orders o ON i.order_id = o.order_id
                            WHERE o.order_status = 'delivered'
                            """,
                        )
                    ),
                    2,
                ),
                round(
                    float(
                        _scalar(
                            conn,
                            "SELECT SUM(price_brl) FROM fact_items WHERE order_status = 'delivered'",
                        )
                    ),
                    2,
                ),
                tolerance=0.01,
            ),
            _make_check(
                "delivered_item_revenue_fact_orders_brl",
                round(
                    float(
                        _scalar(
                            conn,
                            """
                            SELECT SUM(i.price)
                            FROM stg_order_items i
                            JOIN stg_orders o ON i.order_id = o.order_id
                            WHERE o.order_status = 'delivered'
                            """,
                        )
                    ),
                    2,
                ),
                round(
                    float(
                        _scalar(
                            conn,
                            "SELECT SUM(items_revenue_brl) FROM fact_orders WHERE order_status = 'delivered'",
                        )
                    ),
                    2,
                ),
                tolerance=0.01,
            ),
            _make_check(
                "all_freight_brl",
                round(float(_scalar(conn, "SELECT SUM(freight_value) FROM stg_order_items")), 2),
                round(float(_scalar(conn, "SELECT SUM(freight_value_brl) FROM fact_orders")), 2),
                tolerance=0.01,
            ),
            _make_check(
                "delivered_freight_brl",
                round(
                    float(
                        _scalar(
                            conn,
                            """
                            SELECT SUM(i.freight_value)
                            FROM stg_order_items i
                            JOIN stg_orders o ON i.order_id = o.order_id
                            WHERE o.order_status = 'delivered'
                            """,
                        )
                    ),
                    2,
                ),
                round(
                    float(
                        _scalar(
                            conn,
                            "SELECT SUM(freight_value_brl) FROM fact_orders WHERE order_status = 'delivered'",
                        )
                    ),
                    2,
                ),
                tolerance=0.01,
            ),
            _make_check(
                "all_payment_value_brl",
                round(float(_scalar(conn, "SELECT SUM(payment_value) FROM stg_order_payments")), 2),
                round(float(_scalar(conn, "SELECT SUM(payment_value_brl) FROM fact_orders")), 2),
                tolerance=0.01,
            ),
            _make_check(
                "delivered_payment_value_brl",
                round(
                    float(
                        _scalar(
                            conn,
                            """
                            SELECT SUM(p.payment_value)
                            FROM stg_order_payments p
                            JOIN stg_orders o ON p.order_id = o.order_id
                            WHERE o.order_status = 'delivered'
                            """,
                        )
                    ),
                    2,
                ),
                round(
                    float(
                        _scalar(
                            conn,
                            "SELECT SUM(payment_value_brl) FROM fact_orders WHERE order_status = 'delivered'",
                        )
                    ),
                    2,
                ),
                tolerance=0.01,
            ),
            _make_check(
                "foreign_key_violations",
                0,
                len(conn.execute("PRAGMA foreign_key_check;").fetchall()),
            ),
            _make_check(
                "null_english_categories",
                0,
                int(
                    _scalar(
                        conn,
                        """
                        SELECT COUNT(*) FROM dim_product
                        WHERE product_category_en IS NULL OR TRIM(product_category_en) = ''
                        """,
                    )
                ),
            ),
        ]

        spot_candidates = [
            (
                "Repeat customer delivered order",
                """
                SELECT fo.order_id
                FROM fact_orders fo
                JOIN dim_customer dc ON fo.customer_unique_id = dc.customer_unique_id
                WHERE fo.order_status = 'delivered' AND dc.is_repeat_delivered = 1
                ORDER BY fo.order_id ASC
                LIMIT 1
                """,
            ),
            (
                "Multi-item or multi-review delivered order",
                """
                SELECT fo.order_id
                FROM fact_orders fo
                WHERE fo.order_status = 'delivered'
                  AND (
                      fo.item_count > 1
                      OR fo.order_id IN (
                          SELECT order_id FROM stg_order_reviews GROUP BY order_id HAVING COUNT(*) > 1
                      )
                  )
                ORDER BY fo.order_id ASC
                LIMIT 1
                """,
            ),
            (
                "Late delivered order",
                """
                SELECT fo.order_id
                FROM fact_orders fo
                WHERE fo.order_status = 'delivered' AND fo.is_late_delivery = 1
                ORDER BY fo.order_id ASC
                LIMIT 1
                """,
            ),
        ]

        spot_checks: list[dict[str, Any]] = []
        for label, query in spot_candidates:
            row = conn.execute(query).fetchone()
            if row is not None:
                spot_checks.append(_spot_check_order(conn, label, str(row[0])))

    finally:
        conn.close()

    all_passed = all(c["passed"] for c in checks) and all(s["match"] for s in spot_checks)
    return {
        "db_path": str(db_file),
        "all_passed": all_passed,
        "checks": checks,
        "spot_checks": spot_checks,
    }


def render_reconciliation_markdown(report: dict[str, Any]) -> str:
    """Format reconciliation and spot-check results into Markdown."""
    overall = "PASS" if report["all_passed"] else "FAIL"
    lines = [
        "# Phase 2 Star Schema Reconciliation Report",
        "",
        f"- **Database:** `{report['db_path']}`",
        f"- **Overall Status:** **{overall}** ({sum(1 for c in report['checks'] if c['passed'])}/{len(report['checks'])} checks passed)",
        "",
        "## Control-Total & Integrity Checks",
        "",
        "| Check | Staging Expected | Star Schema Actual | Delta | Tolerance | Status |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]

    for chk in report["checks"]:
        status = "PASS" if chk["passed"] else "FAIL"
        exp = f"{chk['expected']:,.2f}" if isinstance(chk["expected"], float) else f"{chk['expected']:,}"
        act = f"{chk['actual']:,.2f}" if isinstance(chk["actual"], float) else f"{chk['actual']:,}"
        lines.append(
            f"| `{chk['name']}` | {exp} | {act} | {chk['delta']:,.2f} | {chk['tolerance']:.2f} | {status} |"
        )

    if report["spot_checks"]:
        lines.extend(
            [
                "",
                "## Spot-Check Verification (3 Orders vs. Raw Staging)",
                "",
                "| Case | `order_id` | Items (Raw/Fact) | Price BRL (Raw/Fact) | Freight BRL (Raw/Fact) | Payment BRL (Raw/Fact) | Latest Review (Raw/Fact) | Match |",
                "| --- | --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for sc in report["spot_checks"]:
            status = "PASS" if sc["match"] else "FAIL"
            lines.append(
                f"| {sc['label']} | `{sc['order_id']}` "
                f"| {sc['raw_item_count']}/{sc['fact_item_count']} "
                f"| {sc['raw_items_price_brl']:,.2f}/{sc['fact_items_revenue_brl']:,.2f} "
                f"| {sc['raw_freight_brl']:,.2f}/{sc['fact_freight_brl']:,.2f} "
                f"| {sc['raw_payment_brl']:,.2f}/{sc['fact_payment_brl']:,.2f} "
                f"| {sc['raw_latest_review']}/{sc['fact_review_score']} | {status} |"
            )

    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for running star-schema reconciliation."""
    parser = argparse.ArgumentParser(description="Reconcile SQLite star schema against stg_* tables.")
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to SQLite database.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_RECONCILE_MD_PATH,
        help="Path to write Markdown reconciliation report.",
    )
    args = parser.parse_args(argv)

    try:
        report = run_reconciliation(args.db_path)
    except (FileNotFoundError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    markdown = render_reconciliation_markdown(report)
    print(markdown)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(markdown, encoding="utf-8")
    print(f"Wrote reconciliation report to {args.out}")

    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
