"""Inventory health: the pandas/NumPy script (src/inventory_health.py) must give the same results as the SQL views
in sql/10_inventory_health.sql, and the North water heater shortfall must show in both measures."""
import sys

import numpy as np
import pytest

from conftest import ROOT

sys.path.insert(0, str(ROOT / "src"))
import inventory_health as ih  # noqa: E402


@pytest.fixture(scope="module")
def py():
    stock, sales = ih.load()
    return stock, ih.turnover(stock, sales), ih.stock_cover(stock, sales)


def test_stock_value_matches_sql(py, one):
    stock, _, _ = py
    assert stock.soh_value.sum() == pytest.approx(float(one("SELECT SUM(soh_value) FROM rpt.stock_value")), abs=1)
    assert len(stock) == one("SELECT COUNT(*) FROM rpt.stock_value")


def test_turnover_matches_sql(py, query):
    _, t, _ = py
    sql = query("SELECT region, category, turnover, days_in_inventory FROM rpt.inventory_turnover")
    m = t.merge(sql, on=["region", "category"], suffixes=("", "_sql"))
    assert len(m) == len(t) == 16
    assert np.allclose(m.turnover, m.turnover_sql, atol=0.011)
    assert np.allclose(m.days_in_inventory, m.days_in_inventory_sql, atol=0.051)


def test_stock_cover_matches_sql(py, query):
    _, _, cov = py
    sql = query("SELECT month, warehouse, material, avg_weekly_sales, cover_weeks FROM rpt.stock_cover")
    m = cov.merge(sql, on=["month", "warehouse", "material"], suffixes=("", "_sql"))
    assert len(m) == len(cov) == len(sql)
    # Both sides round to 1 decimal; a value ending in exactly .x5 can round either way, so allow 0.1
    assert np.allclose(m.avg_weekly_sales, m.avg_weekly_sales_sql, atol=0.101)
    assert np.allclose(m.cover_weeks, m.cover_weeks_sql, atol=0.101, equal_nan=True)


def test_north_water_heater_shortfall_shows(py):
    """The Haridwar shortfall (Oct to Jan) left the North warehouse thin on water heaters:
    the fastest turnover of all 16 region-category pairs, and most of the low-cover product-months."""
    _, t, cov = py
    top = t.sort_values("turnover").iloc[-1]
    assert (top.region, top.category) == ("North", "Water heaters")
    low = cov[cov.status == "Low cover"]
    nwh = low[(low.region == "North") & (low.category == "Water heaters")]
    assert len(nwh) > len(low) / 2
    assert set(nwh.month) <= {"2025-10", "2025-11", "2025-12", "2026-01"}
