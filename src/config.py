"""Shared paths and expected Olist dataset configuration."""

from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAW_DIR = PROJECT_ROOT / "data" / "raw"
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "olist.db"
DEFAULT_AUDIT_MD_PATH = PROJECT_ROOT / "docs" / "raw_audit_summary.md"
DEFAULT_SCHEMA_DIR = PROJECT_ROOT / "sql" / "schema"
DEFAULT_RECONCILE_MD_PATH = PROJECT_ROOT / "docs" / "reconciliation_report.md"
DEFAULT_ANALYTICS_SQL_DIR = PROJECT_ROOT / "sql" / "analytics"
DEFAULT_ANALYSIS_REPORT_PATH = PROJECT_ROOT / "docs" / "phase3_analysis_report.md"
DEFAULT_HEATMAP_PATH = PROJECT_ROOT / "reports" / "figures" / "cohort_retention_heatmap.png"
DEFAULT_ECONOMICS_REPORT_PATH = PROJECT_ROOT / "docs" / "phase4_economics_report.md"
DEFAULT_ROI_WORKBOOK_PATH = PROJECT_ROOT / "reports" / "campaign_roi_simulator.xlsx"
DEFAULT_PBI_EXPORT_DIR = PROJECT_ROOT / "dashboard" / "exports"
DEFAULT_FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"

STAR_SCHEMA_TABLES: tuple[str, ...] = (
    "dim_date",
    "dim_customer",
    "dim_product",
    "dim_seller",
    "fact_orders",
    "fact_items",
)

ANALYTICS_MART_TABLES: tuple[str, ...] = (
    "mart_cohort_retention",
    "mart_kpi_summary",
    "mart_rfm_customers",
    "mart_rfm_segment_summary",
    "mart_second_purchase_funnel",
    "mart_reorder_timing_buckets",
    "mart_first_order_features",
    "mart_customer_churn_risk",
)

ECONOMICS_MART_TABLES: tuple[str, ...] = (
    "mart_segment_ltv",
    "mart_campaign_scenarios",
    "mart_roi_sensitivity",
)


@dataclass(frozen=True)
class ExpectedOlistTable:
    """Metadata describing an expected Olist raw CSV and its staging table."""

    filename: str
    key_columns: tuple[str, ...]


EXPECTED_OLIST_FILES: dict[str, ExpectedOlistTable] = {
    "stg_customers": ExpectedOlistTable(
        filename="olist_customers_dataset.csv",
        key_columns=("customer_id",),
    ),
    "stg_orders": ExpectedOlistTable(
        filename="olist_orders_dataset.csv",
        key_columns=("order_id",),
    ),
    "stg_order_items": ExpectedOlistTable(
        filename="olist_order_items_dataset.csv",
        key_columns=("order_id", "order_item_id"),
    ),
    "stg_order_payments": ExpectedOlistTable(
        filename="olist_order_payments_dataset.csv",
        key_columns=("order_id", "payment_sequential"),
    ),
    "stg_order_reviews": ExpectedOlistTable(
        filename="olist_order_reviews_dataset.csv",
        key_columns=("review_id",),
    ),
    "stg_products": ExpectedOlistTable(
        filename="olist_products_dataset.csv",
        key_columns=("product_id",),
    ),
    "stg_sellers": ExpectedOlistTable(
        filename="olist_sellers_dataset.csv",
        key_columns=("seller_id",),
    ),
    "stg_geolocation": ExpectedOlistTable(
        filename="olist_geolocation_dataset.csv",
        key_columns=("geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng"),
    ),
    "stg_category_translation": ExpectedOlistTable(
        filename="product_category_name_translation.csv",
        key_columns=("product_category_name",),
    ),
}


def resolve_csv_path(raw_dir: Path, filename: str) -> Path | None:
    """Locate a CSV directly inside `raw_dir` or one level down in a subfolder."""
    direct = raw_dir / filename
    if direct.is_file():
        return direct

    if raw_dir.is_dir():
        for child in sorted(p for p in raw_dir.iterdir() if p.is_dir()):
            nested = child / filename
            if nested.is_file():
                return nested

    return None


ALLOWED_SQL_TABLES: frozenset[str] = frozenset(
    set(EXPECTED_OLIST_FILES.keys())
    | set(STAR_SCHEMA_TABLES)
    | set(ANALYTICS_MART_TABLES)
    | set(ECONOMICS_MART_TABLES)
    | {"mart_churn_risk_summary"}
)


def validate_sql_identifier(table_name: str) -> str:
    """Allowlist SQL table identifiers before interpolating into SQL statements."""
    if table_name not in ALLOWED_SQL_TABLES:
        raise ValueError(f"Disallowed SQL table identifier: {table_name!r}")
    return table_name
