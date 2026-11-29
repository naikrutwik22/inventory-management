> Latest: Part D adds genuine-data fitting, seven model configurations, horizon-matched validation/test MAE and RMSE, saved runs, CSV exports and guarded operational restocking. See [PART_D_REPORT.md](PART_D_REPORT.md). Earlier dated sections below record previous phases.

# VyaparAI Kirana

Inventory, point-of-sale and read-only retail analytics for Kirana stores and MSMEs.

## Run locally

```sh
cd backend
python3 -m venv .venv-local
source .venv-local/bin/activate
pip install -r requirements.txt
# Configure MONGODB_URI (or MONGO_URI) and MONGODB_DATABASE in backend/.env.
uvicorn main:app --host 127.0.0.1 --port 8000
```

In another terminal:

```sh
cd frontend
python3 -m http.server 5500
```

Open <http://127.0.0.1:5500/?view=analytics>.

## Analytics sources

- `products`: current catalogue prices, quantity, reorder levels and suppliers.
  No product cost is inferred from its selling price. Averages are explicitly
  unweighted, and price coverage is reported with every inventory valuation.
- `sales`: actual POS receipts; date presets use Asia/Kolkata midnight boundaries.
  Product revenue is before invoice discounts; invoice revenue is after them.
  Historical gross profit requires sale-time cost snapshots, which existing
  receipts do not contain.
- `historical_sales` + `dataset_stores`: stored Favorita monthly aggregates.
  Date bounds select whole months. Daily historical trends are unavailable in
  this MongoDB schema. Volume is never presented as rupees or matched to local
  SKU prices. Promotion groups describe any activity in a store-family-month.

The operational filters, POS dates and Favorita filters are independent. The
seven dashboard sections and Chart.js charts use backend API responses.
Inventory analytics can run even when the historical source is unavailable.
There is no sample-data fallback in the Analytics module.

## Endpoints

`GET /analytics/overview` returns one consolidated operational report for all
related cards, rankings, category charts, risks, restocking and table pagination.
Additional read-only views are `/analytics/product-profitability`,
`/analytics/top-products`, `/analytics/inventory-summary`,
`/analytics/inventory-by-category` and `/analytics/low-stock`.

`GET /analytics/pos` consolidates actual receipts, sales rankings, payment methods
and revenue trends. `GET /analytics/favorita/summary` consolidates historical
facets, monthly/yearly trends, family/store performance and promotion groups.
This avoids a separate large query per chart.

Optional index setup: `python create_analytics_indexes.py`. It only adds a useful
month-first index alongside the existing store-first index. POS has three records
at the verified audit; no unused POS index was added.

## Validation

```sh
pip install httpx
# Offline tests use a nonconnecting placeholder URI for model imports only.
MONGODB_URI=mongodb://127.0.0.1:27017 python -m unittest discover -s ../tests -p 'test_*.py' -v
# Read-only integration check against the configured database and running API:
python ../tests/verify_live_analytics.py
```

See [ANALYTICS_IMPLEMENTATION_REPORT.md](ANALYTICS_IMPLEMENTATION_REPORT.md) for
verified values, formulas, source limitations, screenshots and acceptance results.
The dedicated Favorita Historical Data Explorer now supports an explicitly selected
original daily CSV source as well as MongoDB history. See the Part B notes below.

## Synthetic analytics practice dataset (20 November 2026)

Open <http://127.0.0.1:5500/?view=analytics&preview=1&pos_dataset=demo#biPosPanel>
or choose **Demo sales · 1,500 local receipts** in the POS Dataset selector.
Real POS remains a separate option and the default when no demo URL is selected.

The local file `frontend/data/analytics-demo-sales.json` contains 1,500 explicitly
synthetic receipts, 5,209 line items and 11,358 units across 100 sample-catalogue
products, 540 days, six categories and four payment methods. Prices and costs
come from the project's sample catalogue, not a live database snapshot. Dates,
baskets, discounts and payment choices are reproducible simulated examples.
These records are never mixed with actual receipts or Favorita records, and they
never change inventory quantities or product prices.

The demo view calculates date-filtered daily/monthly trends, quantity/revenue
rankings, payment shares, average basket value, discounted receipt counts,
simulated net gross profit, category contributions and weekday totals from the
underlying receipts. These local demo calculations are an explicit practice mode;
operational inventory and real POS analytics continue to use their MongoDB APIs.

Regenerate the local file without any database access:

```sh
python backend/seed_analytics_demo.py --local --count 1500 --as-of 2026-11-20
```

The optional database mode is `python backend/seed_analytics_demo.py --count 1500`.
It uses the live catalogue, writes only `analytics_demo_sales`, uses deterministic
IDs and insert-only upserts, and verifies preservation of protected collections.
It was **not run successfully** in this session because database network access
was blocked. A restarted backend supports `/analytics/pos?dataset=demo` for that
separate database collection; the current browser demo uses the local file.

Validation: 38 Python tests pass, plus the calculation and UI-renderer checks in
`node tests/test_demo_analytics.cjs`. Local dataset totals and provenance are
recorded in `tests/demo_data_results.json`.

## Favorita Historical Data Explorer — Part B (21 November 2026)

The historical section now supports complete timeline filters, actual year/month
options, dataset-relative presets, multiple stores, searchable families, promotion
filters, volume trends, contribution charts, rankings, period/store comparisons,
server-paginated records and streamed filtered CSV exports.

The original CSV has 3,000,888 daily observations across 54 stores and 33 families,
from 1 January 2013 to 15 August 2017. Select **Original source CSV** explicitly
to explore it. MongoDB source mode preserves monthly granularity until a verified
daily collection is available. No synthetic data is used in this explorer.

Restart the normal API to load the new `/favorita` routes, or use the standalone
CSV server without MongoDB:

```sh
cd backend
python -m uvicorn favorita_app:app --host 127.0.0.1 --port 8001
```

Open <http://127.0.0.1:8001/?view=analytics&favorita_source=csv#biFavorita>.

The safe daily importer is `backend/import_favorita_daily.py`. It defaults to
read-only audit; `--import` enables an isolated, insert-only daily import with
content verification and protected-collection hashes. Actual MongoDB access and
import were blocked in this session. Live browser visual testing was unavailable.

Validation: 56 Python tests, 90 independent full-source/API checks and the
historical renderer/date-filter Node checks passed.
See [FAVORITA_PART_B_REPORT.md](FAVORITA_PART_B_REPORT.md) for requirement status,
source provenance, exact limitations, endpoints, importer commands and evidence.

## Expanded forecasting practice data (22 November 2026)

Open **Analytics → Product forecasting**, or use
<http://127.0.0.1:8001/?view=analytics&preview=1&favorita_source=csv#biForecast>
when running the standalone server described above. The new panel also works
with the normal frontend server; it loads its data locally and does not require
MongoDB or new backend forecasting routes.

- 120 added sample SKUs plus the original 100 sample catalogue entries: **220 products** across six consistent categories.
- **160,600** daily observations: **730 consecutive days per SKU**, 22 November 2024–21 November 2026.
- Features: SKU/date, units sold in packs, simulated selling price, promotion flag, available stock and stockout flag. Product metadata supplies category, pack size and illustrative lead time/safety days.
- Search/category/new-product filters, paginated catalogue, per-product history, 7/14/30-day forecast views and CSV downloads.
- Two transparent baselines: last uncensored observation for each weekday and mean by weekday over eight weeks. An earlier 28-day validation window selects the baseline; a later, separate 28-day test window measures MAE and WAPE. Both exclude stockout days, preserve uncensored zero-sales days and never train on future forecast dates.
- Forecast bands are illustrative absolute-error ranges, not calibrated confidence intervals. Promotions/prices are supplied as potential features; the two simple baselines do not fit their effects.

**All new catalogue/history/forecast data is explicitly simulated.** Existing
operational products, receipt histories and original Favorita records are
unchanged. MongoDB was unavailable, so these are local forecasting additions,
not a claimed database import. The former static `/forecast/category-demand` endpoint now returns an explicit
unavailable response; its invented growth percentages have been removed.

Data is in `frontend/data/forecast-demo/`: `products.csv`, `daily-sales.csv`,
`catalogue.json`, `manifest.json`, and one history/forecast JSON per SKU. The
browser fetches only the selected SKU's daily history. Zero demand and
stockout observations are separate rather than filling unknown days with zero.

Regenerate deterministically from the repository root:

```sh
python3 inventory-management/backend/seed_forecasting_data.py --as-of 2026-11-21 --days 730
```

Validation: **65 Python tests passed**, including full verification of all
160,600 CSV records and 220 product histories, unique SKU/date keys, complete
calendars, supply constraints, deterministic generation, chronological splits,
zero-demand behavior and prevention of holdout leakage into model selection or
test predictions. Existing demo and historical-explorer Node checks also pass.

## Ready-to-present mode

Run `./start-presentation.sh` from the repository root, then open
<http://127.0.0.1:8002/?view=analytics&preview=1&favorita_source=csv#biForecast>.
Keep the terminal open during the demonstration. See
[PRESENTATION_GUIDE.md](PRESENTATION_GUIDE.md) for the short walkthrough and the
formulas/source distinctions to explain to your professor.

The prepared server now includes an isolated, persistent SQLite sample inventory
and POS API. Product edits, checkout, stock deduction and analytics work on the
same origin without MongoDB. The real application continues to use its normal
MongoDB API on port 8000 when opened outside presentation mode. Charts are
bundled locally; core presentation flows no longer depend on a chart CDN.

Presentation fixes include accurate today/yesterday receipt totals, atomic stock
updates, correct decimal-price inputs and zero reorder levels, mobile navigation,
request cancellation that cannot overwrite newer results, cached historical
metadata/counts, cached SKU histories, and an expandable catalogue beneath the
forecast charts. Sample receipts clearly state that no payment was collected.

Validation: 75 Python tests, 90 independent genuine-source assertions, and Node
calculation/control/request-race checks pass. The presentation guide records the
browser flows checked and the remaining distinction between sample data and
real Favorita history.

## Data-grounded Copilot — Part C (23 November 2026)

OpenRouter / NVIDIA Nemotron is also supported. Set these in `backend/.env`:

```env
COPILOT_PROVIDER=openrouter
OPENROUTER_API_KEY=your_key_here
OPENROUTER_MODEL=nvidia/nemotron-3-ultra-550b-a55b:free
```

Restart the backend and use **Test LLM connection**. OpenRouter and NVIDIA receive
the selected question/context; NVIDIA free endpoints advise against confidential
or personal data. Use public Favorita or the labelled presentation data.


Demand forecasting now has a dedicated **Demand Forecasting** sidebar tab at
`?view=forecasting`, with forecast overview, accuracy/model comparison, data
quality and restocking result tabs. Analytics links to this workspace; earlier
`?view=analytics#biForecast` bookmarks redirect to it. Configuration collapses
after a successful run and can be reopened to change the selection. The real
forecast APIs, source separation, evaluation and CSV exports remain connected.

The simulated visual-detection and voice-command panels have been removed.
Copilot now uses one shared read-only backend for operational MongoDB or an
explicit sample-store adapter, genuine Favorita history, and labelled synthetic
forecast results. Answers include data-source provenance, evidence tables,
metrics, filters and calculation notes. Queries support conversational filter
follow-ups, safe text rendering, cancellation, retry and actionable errors.

Set `OPENAI_API_KEY` and optionally `OPENAI_MODEL` server-side, then restart to
activate the conversational LLM with read-only tools. It can retrieve project
knowledge, combine analytics queries, explain implementation and evaluation,
fit real daily/weekly/monthly forecasts and calculate from verified results.
Strict function arguments are validated before tools run. Numeric placeholders
are resolved from evidence on the server. Recent conversation is bounded and
current facts are queried again. See [COPILOT_LLM_REPORT.md](COPILOT_LLM_REPORT.md).

**Data sharing:** questions, recent conversation, selected product analytics and
allowlisted project excerpts are sent to OpenAI when configured. Credentials and
raw customer receipts are excluded. The key stays on the backend. Use **Test LLM
connection** in Copilot to verify a real provider function call; configuration
alone is not proof of connectivity. Without a key, local queries and document
search remain explicitly labelled as local tools, not an LLM.

The operational server now also serves the UI, with its actual origin supplied
by `/app-config.js`. MongoDB setup is lazy, so a failed Atlas SRV lookup no
longer kills HTTP startup. The selected database remains unavailable with an
explicit 503; sample data is never silently substituted.

See [PART_C_REPORT.md](PART_C_REPORT.md) for the audit, verified behavior and
remaining environment configuration. Open the prepared demo at
<http://127.0.0.1:8002/?view=ai-assistant&preview=1>.

## Real demand forecasting — Part D (23 November 2026)

Use Analytics → Demand forecasting at
<http://127.0.0.1:8002/?view=analytics&preview=1&favorita_source=csv#biForecast>.
The real-data module fits genuine original Favorita or actual MongoDB sources;
it does not consume the existing synthetic practice JSON. There is no AI API-key
requirement for statistical fitting. The original practice catalogue remains in
a separate collapsed section.

API: `GET /forecast/metadata`, `POST /forecast/run`, `GET /forecast/runs`,
`GET /forecast/runs/{id}`, `GET /forecast/runs/{id}/export.csv`.
Actual MongoDB/POS access is separately required for operational fitting and
MongoDB run storage. No operational sales or stock records are changed.

Read [the pre-implementation audit](PART_D_AUDIT.md) and
[the methodology and validation report](PART_D_REPORT.md) before demonstrating.
