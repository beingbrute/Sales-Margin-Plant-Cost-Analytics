"""Inventory health from the cleaned files, in pandas and NumPy, without the database.

Calculates the same three things as sql/10_inventory_health.sql, independently:
  - stock on hand (SOH) valued at the standard cost of its month
  - inventory turnover for the year: cost of goods sold / average month-end stock value
  - stock cover in weeks: SOH / average weekly sales over the last 3 months

Writes reporting/inventory_turnover.csv and reporting/stock_cover.csv, and prints the
products with less than LOW_COVER_WEEKS of cover. tests/test_inventory_health.py checks
that these results match the SQL views.

    python src/clean_data.py          (once, to write data/clean)
    python src/inventory_health.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
OUT = ROOT / "reporting"

LOW_COVER_WEEKS = 1.0   # less than one week of stock: at risk of running out before the next transfer
WINDOW_MONTHS = 3


def load():
    stock = pd.read_csv(CLEAN / "warehouse_stock.csv")
    wh = pd.read_csv(CLEAN / "warehouses.csv")[["warehouse", "region"]]
    mat = pd.read_csv(CLEAN / "materials.csv")[["material", "category"]]
    cost = pd.read_csv(CLEAN / "standard_costs.csv")[["material", "valid_from", "standard_cost"]]
    cost["month"] = cost.valid_from.str[:7]

    stock = (stock.merge(wh, on="warehouse").merge(mat, on="material")
                  .merge(cost[["material", "month", "standard_cost"]], on=["material", "month"]))
    stock["soh_value"] = stock.closing_qty.to_numpy() * stock.standard_cost.to_numpy()

    b = pd.read_csv(CLEAN / "billing.csv")
    b = b[b.billing_type == "F2"]
    cust = pd.read_csv(CLEAN / "customers.csv")[["customer", "region"]]
    b = b.merge(cust, on="customer").merge(mat, on="material")
    b["month"] = b.billing_date.str[:7]
    return stock, b


def turnover(stock, sales):
    cogs = sales.groupby(["region", "category"]).cost_at_standard.sum()
    n_months = stock.month.nunique()
    avg_stock = stock.groupby(["region", "category"]).soh_value.sum() / n_months
    t = pd.DataFrame({"cogs": cogs, "avg_stock_value": avg_stock}).reset_index()
    c, s = t.cogs.to_numpy(), t.avg_stock_value.to_numpy()
    t["turnover"] = np.round(np.divide(c, s, out=np.full_like(c, np.nan), where=s > 0), 2)
    t["days_in_inventory"] = np.round(np.divide(365 * s, c, out=np.full_like(c, np.nan), where=c > 0), 1)
    t["cogs"], t["avg_stock_value"] = np.round(c), np.round(s)
    return t.sort_values("turnover").reset_index(drop=True)


def stock_cover(stock, sales):
    months = np.sort(stock.month.unique())
    units = (sales.groupby(["region", "material", "month"]).quantity.sum()
                  .unstack("month").reindex(columns=months, fill_value=0).fillna(0))

    # Rolling 3-month sum along the month axis with a NumPy cumulative sum
    arr = units.to_numpy(dtype=float)
    csum = np.cumsum(np.pad(arr, ((0, 0), (1, 0))), axis=1)
    roll = csum[:, WINDOW_MONTHS:] - csum[:, :-WINDOW_MONTHS]          # windows ending at months[2:]
    window_end = months[WINDOW_MONTHS - 1:]

    # Weeks in each window, from calendar days
    starts = pd.to_datetime(months + "-01")
    ends = starts + pd.offsets.MonthBegin(1)
    days = (ends[WINDOW_MONTHS - 1:].to_numpy() - starts[:len(window_end)].to_numpy()) / np.timedelta64(1, "D")
    weekly = roll / (days / 7.0)

    w = pd.DataFrame(weekly, index=units.index, columns=window_end).stack().rename("avg_weekly_sales").reset_index()
    w.columns = ["region", "material", "month", "avg_weekly_sales"]
    cov = stock[stock.month.isin(window_end)].merge(w, on=["region", "material", "month"], how="left")
    cov["avg_weekly_sales"] = cov.avg_weekly_sales.fillna(0)
    soh, wk = cov.closing_qty.to_numpy(dtype=float), cov.avg_weekly_sales.to_numpy()
    cov["cover_weeks"] = np.round(np.divide(soh, wk, out=np.full_like(soh, np.nan), where=wk > 0), 1)
    cov["avg_weekly_sales"] = np.round(wk, 1)
    cov["status"] = np.select([np.isnan(cov.cover_weeks), cov.cover_weeks < LOW_COVER_WEEKS],
                              ["No sales", "Low cover"], default="OK")
    cols = ["month", "warehouse", "region", "material", "category", "closing_qty", "avg_weekly_sales",
            "cover_weeks", "status"]
    return cov[cols].rename(columns={"closing_qty": "soh_units"}).sort_values(cols[:4]).reset_index(drop=True)


def main():
    stock, sales = load()
    t = turnover(stock, sales)
    cov = stock_cover(stock, sales)
    OUT.mkdir(exist_ok=True)
    t.to_csv(OUT / "inventory_turnover.csv", index=False)
    cov.to_csv(OUT / "stock_cover.csv", index=False)

    overall = t.cogs.sum() / t.avg_stock_value.sum()
    others = t[~((t.region == "North") & (t.category == "Water heaters"))].turnover
    print(f"Inventory turnover, all stock: {overall:.2f} times a year")
    print(f"Range outside North water heaters: {others.min():.2f} to {others.max():.2f}")
    print(t.tail(3).to_string(index=False))
    print(f"\nStock cover: {len(cov):,} product-months, median {np.nanmedian(cov.cover_weeks):.1f} weeks")
    low = cov[cov.status == "Low cover"]
    print(f"Below {LOW_COVER_WEEKS:g} week of cover: {len(low)} product-months")
    print(low.groupby(["region", "category"]).size().rename("product_months").to_string())
    print(f"\nWrote reporting/inventory_turnover.csv ({len(t)} rows) and reporting/stock_cover.csv ({len(cov):,} rows)")


if __name__ == "__main__":
    main()
