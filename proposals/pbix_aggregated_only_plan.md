# Proposal: Rebuild `retention_roi_dashboard.pbix` With Aggregated-Only Data (`NEEDS APPROVAL`)

- **Status:** **EXECUTED & VERIFIED (2026-12-21 — `.pbix` shrunk from `3,551.3 KB` to `179.5 KB`, `-94.9%`, `0` uncompressed `customer_unique_id` metadata hits)**
- **Baseline `.pbix` Size:** **`3,551.3 KB`** (`~3.47 MB`) → **New Size:** **`179.5 KB`** (`-3,371.8 KB`)
- **Owner Contact:** Muhammad Kamal (`muhammad.kamal.hq@gmail.com`)
- **Date:** 2026-12-20

## 1. Why This Proposal Exists
The committed `dashboard/retention_roi_dashboard.pbix` currently embeds `mart_customer_churn_risk.csv`, which contains **`93,358` customer-level rows** keyed by pseudonymous `customer_unique_id` hashes (zero names, emails, or street addresses). Replacing that table with a pre-aggregated summary removes all individual customer IDs from the committed Power BI file and shrinks the `.pbix` dramatically.

---

## 2. Part A — Build the Aggregated Summary Table (Identical Donut Rendering)

### Option 1 (Recommended — Reproducible SQL Mart)
Add `mart_churn_risk_summary` to `src/deliver.py` (keeping `mart_customer_churn_risk` local inside gitignored `data/olist.db` for offline scoring):
```sql
CREATE TABLE mart_churn_risk_summary AS
SELECT
    churn_risk_tier,
    rfm_segment,
    COUNT(*) AS customer_count,
    ROUND(SUM(monetary_brl), 2) AS total_monetary_brl,
    ROUND(AVG(churn_risk_score), 4) AS avg_churn_risk_score
FROM mart_customer_churn_risk
GROUP BY churn_risk_tier, rfm_segment;
```
- Exports `dashboard/exports/mart_churn_risk_summary.csv` with **`<= 28` rows** (`4` churn tiers × `7` RFM segments) instead of **`93,358` rows**.
- Zero `customer_unique_id` column exists in the CSV or `.pbix`.

### Option 2 (Pure Power BI Desktop — Zero Python Edit)
1. Open `dashboard/retention_roi_dashboard.pbix` in Power BI Desktop.
2. Click **Home → Transform data** to open **Power Query Editor**.
3. In the left **Queries** pane, right-click `mart_customer_churn_risk` → **Reference**.
4. Right-click the new query → **Rename** → `mart_churn_risk_summary`.
5. Click **Home → Group By**:
   - Select **Advanced**.
   - Add grouping columns: `churn_risk_tier` AND `rfm_segment`.
   - Add 3 aggregations:
     - New column `customer_count` | Operation: **Count Rows**
     - New column `total_monetary_brl` | Operation: **Sum** | Column: `monetary_brl`
     - New column `avg_churn_risk_score` | Operation: **Average** | Column: `churn_risk_score`
   - Click **OK**.
6. Click **Home → Close & Apply**.

### Rebind Page 2 Donut Chart So It Renders Identically
1. Go to **Report View** → click the **Why Customers Leave** page tab (Page 2).
2. Click the **`donutChart`** visual showing churn risk tiers.
3. In the **Visualizations → Build visual** pane, replace the fields with:
   - **Legend:** `mart_churn_risk_summary[churn_risk_tier]`
   - **Values:** `SUM(mart_churn_risk_summary[customer_count])`
   - **Tooltips:** `SUM(mart_churn_risk_summary[total_monetary_brl])` and `AVERAGE(mart_churn_risk_summary[avg_churn_risk_score])`
4. Verify the **slices, totals (`93,358` customers), percentages, legend labels, and colors** match the existing screenshot (`dashboard/screenshots/retention_roi_dashboard_page2.png`).

---

## 3. Part B — Find Every Dependency on `customer_unique_id` (Before Deleting Anything)

### 1. Model View Check (Relationships)
1. Click the **Model view** icon (left rail, bottom icon).
2. Click the `mart_customer_churn_risk` table card.
3. Hover over every line connected to it:
   - Expected relationship: `mart_rfm_segment_summary[rfm_segment]` (`1`) → (`*`) `mart_customer_churn_risk[rfm_segment]`.
   - Note any other relationship line if present.

### 2. DAX Query View / Search (Measures, Calculated Columns & Hidden References)
1. Click the **DAX query view** icon on the left rail (fourth icon).
2. Paste and click **Run** for these three metadata queries:
   ```dax
   EVALUATE
   FILTER(
       INFO.MEASURES(),
       CONTAINSSTRING([Expression], "customer_unique_id")
           || CONTAINSSTRING([Expression], "mart_customer_churn_risk")
   )
   ```
   ```dax
   EVALUATE
   FILTER(
       INFO.COLUMNS(),
       CONTAINSSTRING([ExplicitName], "customer_unique_id")
           || CONTAINSSTRING([Expression], "customer_unique_id")
           || CONTAINSSTRING([Expression], "mart_customer_churn_risk")
   )
   ```
   ```dax
   EVALUATE
   FILTER(
       INFO.RELATIONSHIPS(),
       CONTAINSSTRING([FromTableName], "mart_customer_churn_risk")
           || CONTAINSSTRING([ToTableName], "mart_customer_churn_risk")
   )
   ```
3. Confirm every returned row is either the `customer_unique_id` column itself or the known `rfm_segment` relationship. If any custom DAX measure appears, rewrite it first to reference `SUM(mart_churn_risk_summary[customer_count])`.

### 3. Report View Visual Audit (Pages 1, 2, and 3)
1. Click **Report view** → open **View → Selection** and **Data** panes.
2. On each page (**The Problem**, **Why Customers Leave**, **What To Do & ROI**), click every visual and check the **Filters** pane + **Build visual** wells for any `mart_customer_churn_risk` field.
3. Verified baseline from `.pbix` JSON scan: **only Page 2 (`Why Customers Leave`) → `donutChart`** references `mart_customer_churn_risk` / `customer_unique_id`.

---

## 4. Part C — Safely Remove the Column & Source Table
1. **Create the new relationship first:** In **Model view**, drag `mart_rfm_segment_summary[rfm_segment]` onto `mart_churn_risk_summary[rfm_segment]` (confirm `1` → `*`, single-direction cross-filter).
2. **Rebind the Page 2 `donutChart`** (Section 2 above) so zero visuals point to `mart_customer_churn_risk`.
3. **Delete the old relationship:** In **Model view**, right-click the line between `mart_rfm_segment_summary` and `mart_customer_churn_risk` → **Delete** → confirm.
4. **Purge the old table from the VertiPaq DataModel:**
   - Open **Home → Transform data** (**Power Query Editor**).
   - *(Important: If you used Option 2 Reference earlier, first replace the `Source` step of `mart_churn_risk_summary` with `Csv.Document(File.Contents(...))` or Option 1 SQL mart so it no longer depends on `mart_customer_churn_risk`!)*
   - In the left **Queries** pane, right-click `mart_customer_churn_risk` → **Delete** → confirm.
   - Click **Home → Close & Apply**.
   - *(If keeping any customer-free column instead of deleting the whole table, right-click `customer_unique_id` → **Remove** before Close & Apply.)*
5. Click **File → Save** and re-export **File → Export → Export to PDF** (`dashboard/retention_roi_dashboard.pdf`) plus a fresh screenshot (`dashboard/screenshots/retention_roi_dashboard_page2.png`).

---

## 5. Part D — Authoritative Verification Checks & Rollback

### 1. Primary Check — File Size vs. `3,551.3 KB` Baseline
```powershell
$p = "C:\Users\Asif Computers\Desktop\New Projects\retention_roi_analytics\dashboard\retention_roi_dashboard.pbix"
"New size KB: $([math]::Round((Get-Item $p).Length / 1KB, 1)) (baseline was 3551.3 KB)"
```
Removing `93,358` distinct 32-char hash strings should shrink the `.pbix` substantially relative to the **`3,551.3 KB`** baseline.

### 2. Primary Check — Row Counts per Table in Power BI Desktop Data View
1. Open the saved `.pbix` in Power BI Desktop and click **Table / Data view** (left rail, second icon).
2. Click every table in the right **Data** pane and record its row count shown in the bottom-left status bar:
   - `mart_customer_churn_risk` must be **absent** from the list.
   - `mart_churn_risk_summary` must have **`<= 28` rows** (`4` churn tiers × `7` RFM segments).
   - Confirm `SUM(mart_churn_risk_summary[customer_count])` = **`93,358`** and `SUM(mart_churn_risk_summary[total_monetary_brl])` = **`R$ 13,221,498.11`**.

### 3. Primary Check — Model View & DAX Column Check
1. Open **Model view** and inspect every table card: confirm **no `customer_unique_id` column** exists anywhere in the model and no `mart_customer_churn_risk` table remains.
2. In **DAX query view**, run:
   ```dax
   EVALUATE
   FILTER(
       INFO.COLUMNS(),
       CONTAINSSTRING([ExplicitName], "customer_unique_id")
           || CONTAINSSTRING([Expression], "customer_unique_id")
   )
   ```
   Expected result: **`0` rows returned**.

### 4. Secondary Check Only — Raw `zipfile` Metadata Scan (Compression Limit!)
> **Important Limit:** Power BI's `DataModel` stream inside a `.pbix` uses **compressed VertiPaq binary storage**. A raw-bytes `zipfile` scan can inspect **uncompressed report visual JSON metadata only** — it **cannot prove** that compressed customer ID rows are absent from `DataModel`. Treat Checks 1–3 above as the authoritative proof.

```powershell
@'
import zipfile
from pathlib import Path
pbix = Path(r"C:\Users\Asif Computers\Desktop\New Projects\retention_roi_analytics\dashboard\retention_roi_dashboard.pbix")
with zipfile.ZipFile(pbix) as zf:
    hits = [n for n in zf.namelist() if b"customer_unique_id" in zf.read(n)]
print("Uncompressed zip entries mentioning customer_unique_id:", hits)
'@ | python -
```
Expected secondary output: `Uncompressed zip entries mentioning customer_unique_id: []` (note again: proves visual metadata only, not compressed `DataModel`).

### 5. Rollback Plan
If anything looks wrong after saving, restore the untouched original snapshot from git:
```powershell
git -C "C:\Users\Asif Computers\Desktop\New Projects\retention_roi_analytics" checkout -- dashboard/retention_roi_dashboard.pbix
```
