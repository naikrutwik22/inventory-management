# VyaparAI — Inventory and Retail Analytics

HTML/CSS/JavaScript frontend, FastAPI backend, MongoDB operational data and
Chart.js analytics for kirana stores and MSMEs.

The project supports inventory and product management, POS receipts, stock
health, profitability, Favorita historical exploration, real demand forecasting with model evaluation and a read-only data-grounded Copilot.

## Run the professor demonstration

```sh
./start-presentation.sh
```

Open <http://127.0.0.1:8002/?view=ai-assistant&preview=1>.
Keep the terminal running. This mode uses persistent **sample** inventory and
receipts in a separate local SQLite database, genuine Favorita CSV history and
real-data forecasting experiments. The older synthetic SKU practice dataset is separate and collapsed. Charts are bundled locally.

On a new machine, create `inventory-management/backend/.venv-presentation` with
Python 3.11 and install `inventory-management/backend/requirements.txt` there.

## Run with operational MongoDB

Configure `inventory-management/backend/.env` using `.env.example`. Do not commit
credentials. From `inventory-management/backend`, run:

```sh
.venv-presentation/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000/?view=ai-assistant>. This server serves both UI and
API. `/app-config.js` supplies the correct API origin and mode, avoiding stale
frontend/backend port assumptions. A separate frontend on port 5500 remains
supported. `/health` verifies MongoDB; `/copilot/status` reports query-engine
configuration separately from database connectivity.

Atlas SRV lookup or connection failures no longer prevent HTTP startup. A data
request returns an explicit 503 instead of silently switching to sample data.

## Real AI Copilot configuration

Set these **server-side** environment variables, then restart FastAPI:

```dotenv
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-4.1-mini
```

With a key, OpenAI selects a structured, validated query using strict function
calling. The application retrieves data, calculates figures with shared
analytics services, and renders the answer and evidence. The model receives the
question, schema, current date and previous query plan; database rows, customer
records and calculated figures are not sent to it. It cannot execute arbitrary
MongoDB/SQL, write stock or create sales.

**Without a key, the UI explicitly identifies limited local data-query mode.**
This mode is a conservative parser, not an LLM. A configured provider failure
also produces a visible warning before using that parser. Live AI connectivity
cannot be claimed until a working API key is supplied.

Example questions:

- How many products do we have?
- Which products need restocking?
- Top 5 products by gross margin
- What is the inventory value?
- What were our sales last month?
- Which products sold the most?
- What payment method was most used?
- Favorita top 5 families in 2016
- Favorita sales in March 2016
- Compare Favorita 2016 vs 2017
- Favorita forecast GROCERY I store 1 next 7 days
- Sample forecast reliability for FCT-01-01-01 (separate synthetic practice)
- And for the next 7 days?

Select the source explicitly when a question is ambiguous. For the local
parser, quote product names or use the exact SKU. Favorita CSV/Mongo storage is
an explicit selection. The assistant shows filters, source labels, figures,
tables, calculation notes and query time. It supports follow-ups, stop, retry
and clearing the conversation. It does not persist chat transcripts.

## Keep data sources separate

| Source | Meaning |
|---|---|
| MongoDB `products` | Operational inventory; counts are queried, not assumed |
| MongoDB `sales` | Recorded operational receipts; stock is never used as sales |
| Local presentation SQLite | 220 seeded sample products and 1,500 initial sample receipts; later sample edits/checkouts persist |
| Favorita original CSV | 3,000,888 genuine external daily store-family observations, 2013-01-01–2017-08-15; sales volume, not local INR revenue |
| Favorita MongoDB | Actual historical collections, preserving available granularity; no silent CSV fallback |
| Forecast practice files | 160,600 synthetic daily observations for 220 SKUs, 2024-11-22–2026-11-21 |

The separate synthetic practice panel uses two statistical baselines, chronological validation and
an independent 28-day test window. MAE and WAPE are stored calculated metrics;
Copilot also computes RMSE directly from stored, non-stockout test predictions.
Forecasts are dated results trained through 2026-11-21. Error bands are
illustrative, not calibrated confidence intervals. The old fixed-percentage endpoint returns 410 and points to the real fitting API.
Operational POS fitting requires sufficient genuine history and a working MongoDB connection.

The former simulated visual-detection and voice-command panels have been
removed. POS supports typed barcode/SKU search and USB-reader keyboard input.

## Real demand forecasting — Part D

Open <http://127.0.0.1:8002/?view=analytics&preview=1&favorita_source=csv#biForecast>.
Choose genuine Favorita CSV/MongoDB or actual operational POS, store/family or
product/category, date range, day/week/month aggregation and horizon. Click
**Fit & evaluate models**. No AI API key is required for time-series fitting.

The backend compares naive, moving averages (3/5/7 periods), seasonal naive,
training-fitted exponential smoothing and damped Holt trend. Earlier expanding
validation origins select the model; a separate later test uses the same horizon
as the requested forecast. Every model reports actual MAE/RMSE, dates and units.
The selected model is then refitted through the historical cutoff for future
predictions. Negative predictions are clipped to zero. No statistical prediction
interval or confidence percentage is claimed.

Missing observations are unknown, not automatically zero. Causal estimates can
be used within training folds only; unknown test targets are never scored.
Incomplete calendar weeks/months are excluded. Monthly stored totals can never
be turned into daily observations. Spikes are preserved by default; optional
training-only IQR capping is explicit. Insufficient selections return diagnostics.

Actual product POS forecasts can support advisory restocking only with sufficient
history, current stock, explicit lead-time/safety-stock assumptions and a forecast
starting today. Favorita family volume cannot be mapped to operational SKUs.
There is no purchase-order or stock write from forecasting.

Runs, model comparisons and forecast/test CSV exports are reproducible. Genuine
CSV runs persist in an isolated local SQLite store. Mongo/POS runs persist in a
separate `demand_forecast_runs` collection when connected; source collections are
never modified. MongoDB remains unavailable in this execution environment, so
live POS fitting and Atlas persistence are not claimed as verified.

See [Part D audit](inventory-management/PART_D_AUDIT.md) and
[implementation and evaluation report](inventory-management/PART_D_REPORT.md).

## Verification

```sh
MONGODB_URI=mongodb://127.0.0.1:27017 inventory-management/backend/.venv-presentation/bin/python -m unittest discover -s inventory-management/tests -p 'test_*.py' -q
node inventory-management/tests/test_demand_forecasting_ui.cjs
node inventory-management/tests/test_copilot_ui.cjs
node inventory-management/tests/test_demo_analytics.cjs
node inventory-management/tests/test_favorita_history_ui.cjs
node inventory-management/tests/test_analytics_requests.cjs
```

See [Part C audit and implementation](inventory-management/PART_C_REPORT.md)
and the [professor demonstration guide](inventory-management/PRESENTATION_GUIDE.md).
