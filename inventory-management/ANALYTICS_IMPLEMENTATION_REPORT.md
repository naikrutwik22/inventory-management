# VyaparAI Analytics — implementation and verification report

Verified on 19 November 2026 against the configured MongoDB database. This report
covers the upgraded Analytics tab; unrelated inventory, checkout, wholesaler and
AI prototype pages retain their existing behaviour.

## Audit findings and root causes

The supplied master prompt described approximately 125 products. The actual
collections contain **137 products**, **99,792 historical sales records**, **54
store metadata documents**, and **3 POS receipts**. These values were queried;
no count is hard-coded into the new dashboard.

The audited product fields are `name`, `sku`, `category`, `quantity`, `cost_price`,
`unit_price`, `low_stock_threshold` and `supplier`. Two products lack a cost price.
Thirty-three existing catalogue records have zero stock and zero prices; their
existing names identify them as placeholders. They were preserved and are visible
in price and stock diagnostics. Two products have negative margins.

Historical documents contain `store_nbr`, `family`, `month` (`YYYY-MM`),
`total_sales`, and `total_onpromotion`. Their stored granularity is monthly, from
January 2013 through August 2017. Raw daily CSVs on disk are a different source;
the upgraded BI page uses the actual MongoDB monthly collection exclusively.

Receipts contain `created_at` BSON datetimes, item product IDs/SKUs, quantities,
prices/subtotals, invoice totals, discounts and payment methods. Existing receipt
lines do **not** contain sale-time cost snapshots.

The earlier implementation mixed operational and historical periods, included
sample/fallback figures and fixed growth claims, and did not provide operational
profitability analysis. The earlier CSV-only explorer also omitted the professor's
required operational sections and used SVG instead of Chart.js. The BI page now
has three independent read-only APIs and no sample-data fallback.

## Sources and separation

| Source | Collections | Meaning |
| --- | --- | --- |
| Operational inventory | `products` | Current prices, stock economics, category margins, risks and restocking |
| Actual POS sales | `sales`; `products` only for stable ID/SKU catalogue matching | Recorded quantities, invoice revenue and payment methods |
| Favorita history | `historical_sales`, `dataset_stores` | Monthly volume, family/store performance and descriptive promotion patterns |

Operational product prices are never applied to Favorita sales. Stock quantities
are never used to infer sales. Current cost prices are never substituted into
historical receipt profit.

## Verified calculations

| Measure | Verified result | Coverage / interpretation |
| --- | ---: | --- |
| Operational products | 137 | Named or SKU-identified current catalogue records |
| Known inventory cost value | ₹2,99,639 | 135 products with known stock and cost |
| Potential retail value | ₹3,90,954 | 137 products with known stock and selling price |
| Comparable priced retail value | ₹3,66,494 | 135 products with both prices |
| Potential inventory gross profit | ₹66,855 | Comparable priced retail minus corresponding known cost |
| Retail value with unknown cost | ₹24,460 | Excluded from potential profit |
| Average product gross margin | 19.66% | Explicitly unweighted; 102 defined product margins |
| Stock at / below reorder level | 36 | Includes out-of-stock products |
| Out of stock | 33 | Stock equals zero |
| Healthy stock | 101 | Stock exceeds reorder level |
| Negative-margin products | 2 | Valid known selling price below cost |
| Zero / invalid-price products | 35 | Includes zero-price records and missing costs |
| Actual POS revenue | ₹312 | 3 stored invoice totals |
| Historical Favorita sales volume | 1,073,644,952.20 | Units / weight, never currency |
| Historical promotion counts | 7,810,622 | Sum of stored monthly counts |

The complete catalogue's retail and known-cost totals have different coverage.
Subtracting ₹2,99,639 from ₹3,90,954 would incorrectly attribute profit to uncosted
products. The valid bridge is **₹3,66,494 − ₹2,99,639 = ₹66,855**; the dashboard
shows this explanation explicitly.

### Formulas

- Profit per unit = selling price − cost price.
- Gross margin (%) = profit per unit / selling price × 100, when selling price > 0.
- Markup (%) = profit per unit / cost price × 100, when cost price > 0.
- Inventory cost value = stock × known cost price.
- Potential retail value = stock × known selling price.
- Potential inventory profit = stock × (selling price − cost price), with both prices known.
- Average category/product margin = unweighted mean of defined product margins.
- Restock target = 2 × reorder level; suggested purchase = max(0, target − stock),
  for products whose stock ≤ reorder level. A zero reorder level requires a manual
  target; no arbitrary minimum purchase is invented.
- High-stock flag = stock > 4 × a positive reorder level. This is not a claim of
  slow turnover or a sales forecast.

Undefined prices/percentages display an em dash. Zero cost permits a defined
100% margin when selling price is positive, but markup remains undefined. Zero
selling price makes gross margin undefined. Negative margins are retained.

## Features implemented

All seven sections are present: Business Overview, Product Profitability, Product
Performance, Inventory Health, Category Analytics, Favorita Historical Sales
Insights, and Restocking Insights. Actual POS performance sits alongside catalogue
performance with its own clearly labelled source.

Operational filters cover search, category, individual product, supplier, positive
or negative margin, zero/invalid prices, low stock, out-of-stock and healthy stock.
They update the backend-driven KPIs, four top-10 rankings, catalogue pagination,
category charts, risks and restocking. Every filter change makes an API request;
requests are debounced for search and superseded requests are cancelled.

Four profitability rankings show all required fields: highest gross margin,
highest profit per unit, highest potential profit and highest inventory cost value.
The complete profitability table supports sorting, 15/25/50/100-row pages and a
CSV export of every matching product, not just the displayed page.

POS filters cover today, yesterday, last 7/30 days, this/previous month,
this/previous year, all history and custom dates. Boundaries use Asia/Kolkata
midnight with an exclusive end. Product performance can show best quantity,
highest product revenue, least-selling products or catalogue products with zero
matched sales. Product revenue is explicitly before invoice-level discounts;
invoice revenue uses final totals.

Favorita filters cover year, month, custom date bounds, store, family, promotion
activity and monthly/yearly aggregation. Date bounds select their whole containing
months. Family and store tables show highest through lowest performance; the
store chart toggles highest/lowest ten. Store Margins / Favorita Volume clearly
switches sources and preserves their independent filters.

Fourteen Chart.js charts use API response data: the 12 specified inventory,
Favorita and POS chart types, plus family-wise and promotion-related historical
trends. Chart instances are destroyed before replacement. Loading, validation,
source-specific errors, retries, empty results and undefined-price states are
handled. Chart PNG downloads and product CSV export are available. No stock,
prices, suppliers, receipts or purchases are changed by Analytics.

## APIs and files

| Endpoint | Response |
| --- | --- |
| `GET /analytics/overview` | Consolidated inventory KPIs, four rankings, categories, health, risks, restocking, paged rows and filter options |
| `GET /analytics/product-profitability` | Paginated filtered profitability rows |
| `GET /analytics/top-products?metric=...` | Top 10 by gross_margin, profit_per_unit, potential_profit or inventory_value |
| `GET /analytics/inventory-summary` | Operational summary and stock health |
| `GET /analytics/inventory-by-category` | Category rollups |
| `GET /analytics/low-stock` | Rule-based restocking shortlist |
| `GET /analytics/pos` | Consolidated actual receipts, trends, payment methods and product sales |
| `GET /analytics/favorita/summary` | Consolidated monthly historical facets, metadata and trends |

Consolidated responses replace the need to call a separate endpoint per chart.
All new responses identify their source. Inputs are validated and driver errors
return safe messages without exposing credentials. Historical and receipt analyses
use MongoDB aggregation facets; the small operational catalogue is projected once
per request with a 10,000-record guard and backend table pagination.

Main implementation files:

- `backend/business_analytics.py`: financial calculations, independent sources and MongoDB aggregations.
- `backend/retail_analytics_routes.py`: validated read-only endpoints and safe errors.
- `backend/main.py`: router registration; historical preloading removed from startup.
- `backend/create_analytics_indexes.py`: one complementary month-first historical index.
- `backend/requirements.txt`: application dependencies.
- `frontend/index.html`: the seven Analytics sections only.
- `frontend/analytics.js`: Chart.js rendering, separate filters, tables, exports and states.
- `frontend/analytics.css`: scoped dashboard styling and mobile layout.
- `tests/test_business_analytics.py`, `tests/test_retail_analytics_routes.py`: financial and HTTP/source-isolation tests.
- `tests/verify_live_analytics.py`, `tests/live_analytics_results.json`: reproducible independent database/API verification and results.
- Both README files: current analytics documentation and links.

Existing source files from the earlier CSV explorer remain separate utilities;
the new dashboard does not call them. Existing legacy prototype API handlers and
unrelated forecasting/AI pages remain outside this upgrade.

## Performance, preservation and testing

Inspected existing indexes: products has `_id` and SKU indexes; history has
`(store_nbr, family, month)`; stores and receipts had `_id` indexes. Added only
`analytics_month_store_family` on `(month, store_nbr, family)` for historical date
ranges. No source documents were modified. No unused receipt index was added for
the three-row collection.

- **30 automated tests passed**, including existing backend tests, financial edge
  cases, data-source isolation, parameter validation and empty POS history.
- **78 live assertions passed** against independent MongoDB queries and the
  running HTTP API. These cover counts, valuation, margins, all four rankings,
  category rollups, filters, pagination, historical monthly/family/store totals,
  promotion groups, actual POS revenue/quantity and 422 validation responses.
- Live results are in `tests/live_analytics_results.json`. The slowest sampled
  request before the complementary index was approximately 1.10 seconds.
- All four collection counts were unchanged. Full document hashes for products,
  receipts and store metadata were unchanged before/after live API verification.
- Browser checks passed for operational filters, empty results, independent POS
  dates, combined historical filters, source switching and all 14 chart canvases.
- Browser console had no errors. Chart data and table output arrived from the
  tested endpoints with HTTP 200; invalid filters returned HTTP 422.
- Desktop width 1440 and mobile width 390 had no page-level horizontal overflow.

## Data-limited features

**Not calculable from the current data:** realized historical product profit,
because receipt lines lack sale-time cost snapshots; full potential inventory
profit for the two uncosted products; and daily Favorita trends from monthly
MongoDB aggregates. The UI shows the limitation rather than fabricated values.
If valid sale-time costs are present on future receipt lines, their historical
gross profit is reported before invoice discounts, with cost coverage counts.

**Intentionally not implemented:** demand forecasting, automatic purchases,
automatic stock updates, and invented mappings from Favorita families to local
SKUs. Restocking is a transparent rule, not a forecast. These omissions preserve
the master prompt's data-integrity requirements.

## Screenshots

### Business overview
![Business overview](docs/analytics/01-overview.jpg)

### Product profitability
![Product profitability](docs/analytics/02-profitability.jpg)

### Product performance and POS
![Product performance](docs/analytics/03-performance.jpg)

![Actual POS charts](docs/analytics/03-pos-charts.jpg)

### Inventory health
![Inventory health](docs/analytics/04-inventory-health.jpg)

### Category analytics
![Category analytics](docs/analytics/05-categories.jpg)

### Favorita history
![Favorita filters and overview](docs/analytics/06-favorita.jpg)

![Favorita historical charts](docs/analytics/06-historical-charts.jpg)

### Restocking
![Restocking insights](docs/analytics/07-restocking.jpg)

### Mobile overview
![Mobile business overview](docs/analytics/mobile-overview.jpg)

## Update — explicitly requested synthetic demo data (20 November 2026)

The later request to add at least 1,000 records is fulfilled by an isolated local
practice dataset: **1,500 synthetic receipts**, **5,209 line items**, **11,358
units**, **100 sample-catalogue products**, **540 days**, **six categories** and
**four payment methods**. The demo is prominently labelled and selectable; it is
never represented as actual counter sales or mixed into real inventory KPIs.

It is stored at `frontend/data/analytics-demo-sales.json`. Totals are simulated:
net receipt revenue ₹13,02,575.80; discounts ₹33,710.20; net gross profit
₹2,02,018.30; average basket value ₹868.38. There are 480 discounted receipts.
These values are computed from the receipt file, not hand-coded into charts.

New operations include category sales contributions, weekday receipt totals,
units sold, average basket value, discount counts and simulated net gross profit.
All existing receipt date presets work on this explicitly selected local mode.
The dataset spans 30 May 2025 through 20 November 2026; broadening the period
changes the calculated results.

No real receipt, stock quantity, product price or Favorita document was changed.
The MongoDB import attempt was blocked by session network restrictions; the
current deliverable is local rather than a claimed successful database insert.
The optional idempotent importer and isolated database analytics route are ready
for use when database access is available. Local-file generation and filtering
never access or modify the database.

Tests: 38 Python tests passed. The Node checks exercise the full 1,500-receipt
file, financial reconciliation, date presets, custom/empty ranges, payment and
category totals, source immutability and the actual UI renderer. Browser visual
retesting was unavailable in this session, so no new screenshot claim is made.


## Part B update — 21 November 2026

The Favorita section has been replaced with the dedicated Historical Data Explorer.
It adds explicit original CSV selection, full timeline/date filtering, multiple
stores, searchable families, promotions, contribution/ranking charts, period and
store comparisons, server pagination and streamed CSV export. The actual source
has 3,000,888 daily records. Validation: 56 Python tests plus 90 independent
source/API assertions and Node renderer checks passed. Current MongoDB import
and live browser acceptance are blocked and are not claimed complete.

See [FAVORITA_PART_B_REPORT.md](FAVORITA_PART_B_REPORT.md) for the complete audit,
requirements matrix, implementation details and outstanding operational checks.
All screenshots above predate Part B.
