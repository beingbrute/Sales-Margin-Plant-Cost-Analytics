-- =====================================================================
-- 10  Inventory health: stock value, inventory turnover, stock cover
-- =====================================================================
-- Stock on hand (SOH) is the month-end closing quantity in mm.warehouse_stock.
-- Stock is valued at the standard cost valid in that month.

-- Month-end stock on hand and its value at standard cost, per warehouse and product
CREATE OR REPLACE VIEW rpt.stock_value AS
SELECT w.month, w.warehouse, h.region, w.material, m.category,
       w.closing_qty AS soh_units,
       c.standard_cost,
       round(w.closing_qty * c.standard_cost, 2) AS soh_value
FROM mm.warehouse_stock w
JOIN ref.warehouses h USING (warehouse)
JOIN ref.materials m USING (material)
JOIN ref.standard_costs c ON c.material = w.material
                         AND c.valid_from = to_date(w.month || '-01', 'YYYY-MM-DD');

-- Inventory turnover for the year: cost of goods sold / average month-end stock value.
-- COGS is the standard cost of invoiced units (F2), the same basis the margin views use.
CREATE OR REPLACE VIEW rpt.inventory_turnover AS
WITH cogs AS (
    SELECT region, category, SUM(cost_at_standard) AS cogs
    FROM rpt.sales_lines WHERE billing_type = 'F2'
    GROUP BY 1, 2
), stock AS (
    SELECT region, category, SUM(soh_value) / COUNT(DISTINCT month) AS avg_stock_value
    FROM rpt.stock_value
    GROUP BY 1, 2
)
SELECT region, category,
       round(cogs, 0) AS cogs,
       round(avg_stock_value, 0) AS avg_stock_value,
       round(cogs / avg_stock_value, 2) AS turnover,
       round(365 * avg_stock_value / cogs, 1) AS days_in_inventory
FROM cogs JOIN stock USING (region, category);

-- Stock cover in weeks at each month end, per warehouse and product:
-- SOH / average weekly sales over the last 3 months (this month and the two before).
-- A product with no sales in the window gets no cover figure (NULL), not zero.
-- The first two months of the year have no full 3-month window and are left out.
CREATE OR REPLACE VIEW rpt.stock_cover AS
WITH months AS (
    SELECT DISTINCT month, to_date(month || '-01', 'YYYY-MM-DD') AS m0 FROM mm.warehouse_stock
), sold AS (
    SELECT region, material, month, SUM(quantity) AS units
    FROM rpt.sales_lines WHERE billing_type = 'F2'
    GROUP BY 1, 2, 3
), win AS (
    SELECT s.month, s.warehouse, s.region, s.material, s.category, s.soh_units,
           COALESCE(SUM(d.units), 0) AS units_3m,
           -- weeks in the 3-month window, by calendar days
           ((mo.m0 + INTERVAL '1 month')::DATE - (mo.m0 - INTERVAL '2 months')::DATE) / 7.0 AS weeks_3m
    FROM rpt.stock_value s
    JOIN months mo ON mo.month = s.month
                  AND mo.m0 >= (SELECT MIN(m0) FROM months) + INTERVAL '2 months'   -- first two months have no full window
    LEFT JOIN sold d ON d.region = s.region AND d.material = s.material
                    AND to_date(d.month || '-01', 'YYYY-MM-DD') BETWEEN mo.m0 - INTERVAL '2 months' AND mo.m0
    GROUP BY 1, 2, 3, 4, 5, 6, mo.m0
)
SELECT month, warehouse, region, material, category, soh_units, units_3m,
       round(units_3m / weeks_3m, 1) AS avg_weekly_sales,
       round(soh_units / NULLIF(units_3m / weeks_3m, 0), 1) AS cover_weeks
FROM win;
