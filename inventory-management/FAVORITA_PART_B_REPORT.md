# Favorita Historical Data Explorer — Part B

Implemented 21 November 2026 against **Pasted text(3).txt — MASTER IMPLEMENTATION PROMPT PART B**. Implementation and offline validation are complete. The live MongoDB audit/import and browser visual acceptance remain blocked by this execution environment. This report does not claim those actions succeeded.

## Verified source audit

The audit ran before Part B edits against the existing SQLite index, whose fingerprint matches the original local CSV files. A separate verification then streamed the original `train.csv` independently and reconciled counts and sales totals with the new API.

| Property | Verified original CSV result |
|---|---|
| Observations | 3,000,888 genuine daily store-family records |
| First date | 2013-01-01 |
| Last date | 2017-08-15 |
| Available periods | 56 months; 2013–2017, with 2017 ending in August |
| Stores / families | 54 / 33 |
| Missing dates, stores, families, sales, promotion counts | Zero in each field |
| Duplicate date + store + family keys | None found |
| Source | `backend/data/store-sales-time-series-forecasting/train.csv` |

See `tests/favorita_part_b_audit.json` and `tests/favorita_history_results.json`.

**MongoDB is a separate, unverified current source.** A read-only connection attempt failed with `ConfigurationError` under this session's network restrictions. The last successful audit, on 19 November, found 99,792 monthly `historical_sales` records, 54 `dataset_stores`, 137 products and 3 receipts. These are historical audit values, not refreshed counts. No daily import has been executed here.

## Delivered functionality

| Requirement | Implementation and acceptance status |
|---|---|
| Dedicated historical explorer | Integrated into Analytics at `#biFavorita`; implemented and renderer tested |
| Dataset and selection KPIs | Source count/coverage/stores/families plus matching count, sum, average, coverage and dimensions; verified against actual CSV |
| Complete timeline and calendar selectors | Years and actual available months come from metadata; month options depend on year; partial August 2017 supported |
| Dates and validation | All history, selected year/month, custom range, latest 7/30 dataset days; strict dates, bounds and overlapping year validation |
| Store filters | Multiple stores, all stores, actual city/state/type/cluster cards; missing metadata is shown explicitly |
| Family filter | Searchable browser datalist; family rankings/table drill-down; literal record search by family/date/store/city/state |
| Promotion filters | All/positive activity/zero activity; applied by backend before aggregation and pagination |
| Trends | Daily, weekly, monthly, yearly for actual daily sources; monthly/yearly only for monthly MongoDB records; long daily ranges use a labelled weekly chart |
| Family analytics | Highest/lowest 10 horizontal bars, contribution doughnut including remaining families, complete ranked family table, sales shares and record counts |
| Store analytics | Highest/lowest rankings, all-store metadata/performance table, matching coverage and selected-store comparison trends |
| Promotion analytics | Totals, counts, average volume per observation, comparison bars and time trends; unknown statuses are distinct |
| Historical record table | Server pagination, first/previous/next/last, 25/50/100 rows, stable sorting by date/store/family/sales/promotion, count of matching rows |
| Filtered export | Streamed CSV of all matching observations, independent of page; count endpoint and response header; formula-safe text cells |
| Comparisons | Month A/B, year A/B, store A/B; retained relevant filters, totals, differences, zero-safe percentage changes, trends and family contributions |
| Partial coverage | Date bounds clipped to source coverage and flagged; observation counts and matching first/last dates shown; no annualization |
| Backend endpoints | `/favorita/metadata`, `/summary`, `/trends`, `/category-performance`, `/store-performance`, `/promotion-analysis`, `/records`, `/export-info`, `/export.csv`, `/compare-months`, `/compare-years`, `/compare-stores` |
| MongoDB query design | Date/store/family match before projection; safe numeric/date conversion; consolidated aggregation facets; bounded record pages and cursor CSV streams; code and pipeline construction tested, live execution blocked |
| Daily MongoDB importer | Prepared and simulated idempotence/preservation verified; actual database execution blocked |
| Current MongoDB schema/count/date/null/duplicate/index audit | Read-only audit script prepared; execution blocked by connection restrictions |
| Browser visual acceptance/screenshots | Not performed for Part B; browser execution and local socket binding unavailable |

No requested functional area is deliberately omitted. The blocked rows remain outstanding operational acceptance tasks. MongoDB behavior has not received the same real-source integration verification as CSV mode.

## Data integrity and source rules

- Operational products, costs, prices, stock and receipts are never joined to Favorita volume as if they were historical financial results.
- No real collection was modified in this session. The new explorer endpoints are read-only.
- CSV mode is an **explicit selection**, labelled as the original daily dataset. It is never silently substituted for MongoDB and contains no synthetic records.
- The separate 1,500-receipt synthetic POS practice dataset remains isolated and labelled. It is not used by the historical explorer.
- Monthly MongoDB observations retain their actual granularity. Custom days select the whole containing months and the UI explains that daily values cannot be reconstructed. Calendar bounds are not labelled as observed daily coverage.
- Sales are original units/weights, not currency. Average means `SUM(sales) / matching record count`, including zero-sales records. Missing numeric values are not invented.
- Promotion activity means the stored promotion count is greater than zero. Observed differences are descriptive, not causal effects.
- Large fact datasets stay server-side. The browser receives bounded record pages and small grouped responses; CSV downloads stream directly rather than buffering millions of records in JavaScript.

## Import safety

`backend/import_favorita_daily.py` defaults to a **read-only audit**. Explicit `--import` writes only the separate `favorita_daily_sales` and `favorita_import_metadata` collections.

The importer validates the entire original source before mutations, requires unique increasing source IDs, uses bounded batches of insert-only upserts, and creates a unique `(date, store_nbr, family)` index plus store/date and family/date indexes. Re-running an already complete, matching source verifies its stored content and skips repeat import batches. Unmanaged existing daily data or a different source fingerprint cause a stop. In-progress imports are excluded from the explorer until verification completes.

Verification reconciles record count, min/max dates, sales total and every canonical record's SHA-256 fingerprint. Protected collections (`products`, `sales`, `historical_sales`, `dataset_stores`) are hashed before and after. A changed protected collection fails verification instead of being silently ignored. This check can also detect unrelated concurrent writes; schedule the import when those collections are stable.

No collection is dropped, deleted, replaced or repriced. Daily imports do not overwrite monthly history.

## Validation performed

- **56 Python tests passed**, including 18 new Part B tests. Hand-checkable fixtures cover calculations, boundary dates, available periods, multi-filter behavior, promotions, literal search, sorting/pagination, empty results, invalid ranges, zero comparison baselines, monthly limitations, long daily ranges, API errors/CSV headers and importer validation/idempotence/preservation.
- **90 independent real-source checks passed** across all 3,000,888 original CSV records. Verification covered first/middle/last dates, each available year, a multi-year range, combined filters, promotion groups, highest/lowest families/stores, three comparison types, page boundaries/sizes, streamed CSV count/sum, actual-source ASGI API queries and invalid ranges. Runtime: about 42 seconds.
- Node checks passed for the actual historical explorer renderer, chart totals, family shares, store rankings, pagination, dependent month options, latest-dataset-day presets and partial last-month clipping.
- Existing local 1,500-receipt calculations and actual POS demo renderer checks passed.
- Python compile checks and JavaScript syntax checks passed for changed modules.

ASGI tests exercise the application in-process; they do not establish live HTTP or MongoDB connectivity. The renderer harness is not a visual browser test. Existing screenshots in the Part A report predate Part B and are not presented as screenshots of this change.

## Run and review

Restart the normal backend to register the newly added `/favorita` routes. Then open:

`http://127.0.0.1:5500/?view=analytics&favorita_source=csv#biFavorita`

Alternatively, run the genuine daily CSV explorer without needing MongoDB access:

```sh
cd inventory-management/backend
# Use your existing virtual environment with requirements.txt installed.
python -m uvicorn favorita_app:app --host 127.0.0.1 --port 8001
```

Open `http://127.0.0.1:8001/?view=analytics&favorita_source=csv#biFavorita`.
This standalone server hosts the existing frontend and the new CSV explorer routes. Other inventory/POS features continue to use their normal API on port 8000.

When MongoDB access is available, use the configured `MONGODB_URI` (or `MONGO_URI`) and `MONGODB_DATABASE` from `backend/.env`:

```sh
cd inventory-management/backend
python import_favorita_daily.py --report ../tests/favorita-mongo-audit.json
python import_favorita_daily.py --import --report ../tests/favorita-mongo-import.json
```

Run the read-only audit first and review its schema, missing values, duplicate groups and indexes. The importer then verifies preservation and the daily source before marking it complete. Refresh the explorer metadata after import (or allow its 60-second metadata cache to expire), then select MongoDB historical records.

Reproduce offline validation from the project root:

```sh
MONGODB_URI=mongodb://127.0.0.1:27017 python -m unittest discover -s inventory-management/tests -p 'test_*.py' -q
python inventory-management/tests/verify_favorita_history.py
node inventory-management/tests/test_favorita_history_ui.cjs
node inventory-management/tests/test_demo_analytics.cjs
```
