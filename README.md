# Sales, Margin & Plant Cost Analytics

Analysis for the COO's office of a consumer electricals manufacturer: what moved sales and margin over the year, what each plant line really cost, where the supply chain lost money, and what to do about it.

> **The company and data are synthetic.** Orvane Electricals (fans, wires, water heaters, stabilisers; 3 plants, 4 regional warehouses, 400 customers) is invented. The data was generated with nine business problems planted in it, so the analysis can be checked against a known answer. Table layouts follow SAP extracts (VBRK/VBRP billing, AFKO production orders, CK11 standard costs, STO transfers, MB52 stock, FAGLFLEXT ledger); no real SAP system or company data was used.

**Period:** April 2025 – March 2026 · **Billing lines:** 156,494 after cleaning · **Net sales:** ₹2,590.6 crore

## What the analysis found

| Area | Finding | Value |
|---|---|---|
| Margin | Copper rose 18% (Jul–Sep) and wire prices stayed flat until October: wire gross margin fell from 20.1% to 8.0%, then recovered after a 12% price increase | ₹6.8 crore lost before the increase |
| Discounts | East distributors got discounts above the 12% policy in Oct–Dec; 20 accounts took 57% of it | ₹5.19 crore |
| Plants | Baddi stabiliser line STB-L1 was down 21 days in November: ₹4,143 per unit against a standard of ₹2,107 | 97% over standard |
| Supply chain | Haridwar could not meet North water heater demand in winter: 15,812 units not shipped and extra freight from Hosur | ₹4.22 crore margin + ₹1.09 crore freight |
| Inventory | Stock turned 18.65 times a year overall and 17.6 to 18.4 times in every other region and category, but North water heaters turned 28.65 times (12.7 days in inventory): the same shortfall seen from the stock side. 13 of the 14 product-months with under one week of stock cover were North water heaters, October to January | 12.7 vs about 20 days in inventory |
| Channels | E-commerce has a 28.0% gross margin but 5.5% goes on freight, leaving the lowest contribution (22.5%) | ₹0.64 crore per point of freight |
| Quality | Water heater WH006 from Hosur: 6.9% of January and 5.3% of February invoices returned (normal 0.8%) | ₹0.98 crore returned |
| Competition | West premium fan share halved (18% → 9%) from August; sales field notes about cheaper competitor BLDC fans rose from about 20% to 54% of West notes | ₹2.6 crore margin |
| Reconciliation | Billing and ledger differ by ₹30.63 crore in December and the reverse in January: invoices booked in the wrong month, not lost | Explained cut-off |

**Recommendation (business case):** of three ways to supply the North next winter, overhauling the Haridwar line and pre-building only the remaining shortfall costs ₹2.61 crore a year, against ₹5.27 crore for doing nothing and ₹4.56 crore for pre-building everything. Payback about one year; the answer holds for carrying rates from 10% to 30%.

## What is in the repo

| Output | File | Built with |
|---|---|---|
| Leadership deck (8 slides) | [`deck/orvane_fy26_leadership_review.pdf`](deck/orvane_fy26_leadership_review.pdf) (.pptx alongside) | PowerPoint |
| Dashboard: sales & margin, margin bridge, plants & supply chain, risks & reconciliation, inventory | `powerbi/orvane_coo_office.pbix` | Power BI |
| Business case and copper what-if (live formulas, yellow assumption cells) | `excel/business_case.xlsx` | Excel |
| Inventory health: stock on hand value, inventory turnover and weeks of stock cover, recalculated in pandas and NumPy | `reporting/inventory_turnover.csv`, `reporting/stock_cover.csv` | SQL + Python (NumPy) |
| Monthly review packs, built only after billing reconciles to the ledger | `reviews/review_pack_<month>.xlsx` | Python + Excel |
| Ad hoc log: 10 COO-office questions, each with query, result and answer | [`docs/adhoc_log.md`](docs/adhoc_log.md) | SQL |
| Market brief: Orvane against Polycab, Havells, V-Guard and Crompton FY26 results, with sources | [`docs/market_brief.md`](docs/market_brief.md) | Public filings and earnings calls |
| Design, metric definitions, planted problems | [`docs/design.md`](docs/design.md) | |
| Data dictionary (49 tables and views) | [`docs/data_dictionary.md`](docs/data_dictionary.md) | Generated from the database |
| Monthly refresh SOP | [`docs/sop_monthly_refresh.md`](docs/sop_monthly_refresh.md) | |
| Templates: inputs register, analysis request, business case, deck | `templates/` | Excel, Markdown |

## Screenshots

**Sales & Margin**
![Sales and margin page](images/powerbi_sales_margin.png)

**Margin Bridge** (October, wires: price +₹781.1 lakh)
![Margin bridge page](images/powerbi_margin_bridge.png)

**Plants & Supply Chain**
![Plants and supply chain page](images/powerbi_plants_supply.png)

**Risks & Reconciliation**
![Risks and reconciliation page](images/powerbi_risks_recon.png)

**Inventory** (North water heaters: 28.65 turns a year, 13 of the 14 low-cover product-months)
![Inventory page](images/powerbi_inventory.png)

**Business case (Excel)**
![Business case sheet](images/excel_business_case.png)

## Power BI model

`powerbi/orvane_coo_office.pbix` imports 13 reporting views from PostgreSQL (`rpt` schema). Every metric is defined once in SQL and the report only aggregates it, so each figure can be checked against `python src/show.py <topic>`.

### Tables and relationships

| Table | Type | Rows | Notes |
|---|---|---|---|
| Months | Dimension (DAX table from `sales_monthly`) | 12 | Month name sorted by Month start |
| Categories | Dimension | 4 | |
| Regions | Dimension | 4 | |
| sales_monthly | Fact | 768 | |
| margin_bridge_long | Fact | 1,100 | One row per bridge effect, for the waterfall (`sql/08_powerbi.sql`) |
| plant_cost | Fact | 96 | |
| fill_rate | Fact | 192 | |
| days_of_stock | Fact | 192 | |
| discount_leakage | Fact | 192 | |
| return_rates | Fact | 744 | Linked to Months on `invoice_month` |
| extra_freight, short_shipments | Fact | 4 each | |
| reconciliation_summary | Fact | 12 | |
| risk_opportunity | Unlinked | 9 | Full-year values for the register |
| inventory_turnover | Fact | 16 | One row per region and category for the year |
| stock_cover | Fact | 2,080 | One row per warehouse, product and month (June to March) |

- Fact views share three dimension tables, with **27 many-to-one, single-direction relationships**: 11 to Months, 9 to Categories and 7 to Regions.
- "Autodetect new relationships" is switched off; every relationship was added by hand.
- `margin_bridge_long` is deliberately not linked to Regions. Its `scope` column holds either "All" or a region name and has its own slicer.

### Measures

19 measures in a `_Measures` table: net sales, gross margin %, contribution margin %, freight %, units, discount above policy, plant utilisation, cost per unit vs standard, conversion variance, fill rate, extra freight, margin lost, return rate, billing vs ledger difference and the margin-bridge effects. Four inventory measures were added later: inventory turnover (COGS ÷ average stock value), days in inventory, stock cover in weeks (SOH ÷ average weekly sales, weighted, not an average of averages) and low-cover product-months (cover under 1 week).

### A measure that doubled the total

My first `Bridge effect` measure returned 9,34,24,260, exactly twice the expected value. The bridge table holds each effect once for "All" and again split by region, so summing every row counted the company total twice. The fix filters to the company-wide rows:

```DAX
Bridge effect (all regions) =
CALCULATE ( [Bridge effect], margin_bridge_long[scope] = "All" )
```

This returns 4,67,12,126, which equals March gross margin minus April's. The doubling also confirmed that the four regions add up exactly to the All total.

### Pages

1. **Sales & Margin:** KPI cards, gross margin % and net sales by category, and a channel table (gross margin, freight, contribution margin) with a CM % gradient.
2. **Margin Bridge:** single-select month, category and scope slicers and a waterfall chart. The all-months matrix and the discount chart are excluded from the month slicer with Edit interactions.
3. **Plants & Supply Chain:** utilisation matrix, cost vs standard for the selected line, North freight and margin lost, fill rate (values below 1 coloured by a rule) and the WH006 return rate by plant.
4. **Risks & Reconciliation:** the risk and opportunity register, and billing vs ledger by month with the December–January cut-off shown in red.
5. **Inventory:** turnover, days in inventory and low-cover count cards, a turnover matrix by region and category with a gradient, stock cover by month and category, the products under one week of cover, and a region slicer.

A **Checks** matrix matches the SQL for every headline figure, for example net sales 25,90,55,95,950, gross margin 25.5%, contribution margin 24.2%, units 63,23,351, fill rate 99.8%, billing vs ledger 0, inventory turnover 18.65, days in inventory 19.6, stock cover 2.8 weeks and 14 low-cover product-months for the full year. The monthly refresh SOP (`docs/sop_monthly_refresh.md`) requires this check to pass before the report is sent.

### Report performance

Checked with Power BI Performance Analyzer, by refreshing the visuals on every page straight after opening the file. Exports: `powerbi/perf_before.json` (before the Inventory page) and `powerbi/perf_after.json`.

| Page | Visuals | Page ready, before | Page ready, after | Slowest DAX query, after |
|---|---|---|---|---|
| Checks | 1 | 0.29 s | 0.09 s | 20 ms |
| Sales & Margin | 11 | 0.41 s | 0.42 s | 22 ms |
| Margin Bridge | 8 | 0.28 s | 0.28 s | 21 ms |
| Plants & Supply Chain | 7 | 0.43 s | 0.50 s | 28 ms |
| Risks & Reconciliation | 5 | 0.23 s | 0.23 s | 13 ms |
| Inventory (new) | 6 | — | 0.30 s | 17 ms |

- Every page is ready in about half a second; the new Inventory page added no noticeable load.
- Most of each visual's time is drawing, not calculating: DAX queries take under 30 ms. The model stays small because every metric is calculated once in the SQL views and the report only aggregates it, and all relationships are single-direction.
- The Checks page fell from 164 ms to 20 ms of DAX time because in the first run it was the first query after the file was opened, before anything was cached. Nothing was changed to cause it. Plants & Supply Chain moving from 0.43 s to 0.50 s is run-to-run variation.
- Merging the four KPI cards on Sales & Margin into one visual was considered and not done: the page already loads in 0.4 s, so the saving would not be worth the risk to its formatting.

## How it works

```
data/raw (SAP-style extracts, with errors)  →  src/clean_data.py (5 rules, each counted)
   →  PostgreSQL schemas ref, sd, pp, mm, fi, inp  →  sql/ views in schema rpt (every metric defined once)
   →  Excel business case · Power BI · review pack · ad hoc log · tests
```

- **Cleaning:** dates in two formats, old material codes, wire quantities in metres, duplicate lines and missing regions are fixed by documented rules; every row changed is logged in `etl.cleaning_log`. Duplicates are removed last, after the other rules have made them identical.
- **Margin bridge:** each month's change in gross margin split into volume, mix, price, cost and returns. The five add up exactly to the change.
- **Reconciliation:** billing is matched to ledger revenue every month. The review pack script stops if a difference is not explained by a cut-off.
- **Field notes:** 1,200 sales visit notes were tagged into 7 themes with a local language model (qwen3:4b via Ollama). Accuracy: 99.2% against the generator's answer key and 39 of 40 in a hand check. The notes are synthetic and cleaner than real ones, so real accuracy would be lower.
- **Inventory health:** stock on hand (SOH) is valued at the standard cost of its month. Turnover is COGS ÷ average month-end stock value for the year, by region and category. Stock cover is SOH ÷ average weekly sales over the last 3 months, per warehouse and product; under one week is flagged as low cover. `sql/10_inventory_health.sql` defines the views, and `src/inventory_health.py` calculates the same figures from the cleaned files with pandas and NumPy (a cumulative sum for the rolling 3-month sales), without the database.
- **Tests:** 38 pytest tests in five groups: planted findings are found, data integrity (including no line above 100% utilisation), an independent pandas recalculation that must match the SQL views, the review pack refusing an unexplained difference, and the inventory health script matching the SQL views.

## How to run it

Needs Python 3.11+, PostgreSQL and (only for re-tagging field notes) Ollama with `qwen3:4b`.

```
pip install -r requirements.txt
python src/generate_data.py                      # writes data/raw and the answer key
python src/clean_data.py                         # writes data/clean and the cleaning log
python src/load_data.py --port 5432              # creates database orvane, loads tables, builds views
python -m pytest -s -v tests --port 5432
python src/inventory_health.py                   # turnover and stock cover, writes reporting/
python src/show.py margin --port 5432            # topics: sales, margin, bridge, plants, supply, recon, register, notes
python src/build_review_pack.py --month 2026-01 --port 5432
python src/export_reporting.py --port 5432 && python src/build_business_case.py
python src/build_adhoc_log.py --port 5432
```

The PostgreSQL password is asked for when needed (or read from `PGPASSWORD`) and never stored. The full monthly routine is in [`docs/sop_monthly_refresh.md`](docs/sop_monthly_refresh.md).

## Limits

- Synthetic data: the project shows the analysis, not experience inside a manufacturing company or with real teams. Inputs from sales, plants, supply chain and finance are simulated in the inputs register.
- The data does not model weather, regulation changes (such as fan star ratings) or receivables, all of which mattered in the real industry in FY26 (see the market brief).

Aditya Ranjan · [LinkedIn](https://www.linkedin.com/in/aditya-ranjan-data) · [GitHub](https://github.com/beingbrute)
