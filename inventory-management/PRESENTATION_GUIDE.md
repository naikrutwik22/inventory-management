# Professor demonstration

## Start

From the repository root, run:

```sh
./start-presentation.sh
```

Keep that terminal open. Open:

<http://127.0.0.1:8002/?view=analytics&preview=1&favorita_source=csv#biForecast>

Port 8002 is the prepared presentation server. It serves the frontend, charts,
local sample inventory/POS APIs and genuine Favorita explorer from one origin.
No MongoDB credentials, external fonts or chart CDN are needed for this demo.
A project-local virtual environment is already prepared on this computer.
For a new machine, create `backend/.venv-presentation` with Python 3.11 and install
`backend/requirements.txt` there first.

## Suggested demonstration: about five minutes

1. **Products & Stock:** show 220 sample SKUs, search for `FCT-01-01-01`, edit its quantity and demonstrate the low-stock status. Sample product edits persist locally.
2. **Quick Billing:** search that SKU, add one unit, complete a sample checkout and open the demonstration receipt. Stock is deducted by the server. The receipt is explicitly marked as simulated; no payment is collected.
3. **Analytics:** show inventory valuation, gross margin, low-stock recommendations and the sample receipt charts. The dashboard's “today” figures use actual receipt timestamps in India time.
4. **Demand Forecasting sidebar tab:** use genuine Favorita CSV, store 1, family GROCERY I. Reopen **Configure your forecast** and fit a 30-day horizon. The overview shows future demand and held-out errors. Open **Accuracy & models** to show the three validation origins, separate final test, holdout chart and comparison table; **Data quality** shows missing periods and fitting details; **Restocking** explains which operational inputs are needed. Then select monthly data and a 3-month horizon. Explain that partial August 2017 is excluded and missing December observations remain unknown. Forecast dates follow the historical cutoff, not today. CSV exports are in **Forecast periods & reproducible exports**. Synthetic practice is separate in the learning lab.

5. **Favorita:** select 2017 and August, apply filters and show 26,730 observations through 15 August. Reset to all available history to show 3,000,888 genuine observations. Demonstrate family/promotion/store filters, pagination or CSV export.

6. **Copilot:** open AI Copilot. Ask “How many products do we have?”, “Which products need restocking?” and “Top 5 products by gross margin”. These answers use the current sample database, including your product edits. Then ask “Favorita top 5 families in 2016” to show a separate genuine historical source. Ask “Favorita forecast GROCERY I store 1 next 7 days” and follow up with “And for the next 14 days?”. Show the source and supporting figures.

Copilot is labelled **limited local data-query mode** until `OPENAI_API_KEY` is
configured in `backend/.env`. Do not present that mode as an LLM. Set the key
server-side and restart to enable LLM conversation, then use **Test LLM connection**.
Ask “Explain our forecasting evaluation for my viva” or “How does the project
keep operational sales and Favorita separate?” Then combine inventory and sales
questions and expand the cited evidence. The model receives questions, bounded
recent conversation, selected analytics and project excerpts; it does not receive
credentials or raw customer receipts. No key is exposed in the browser.
A working operational MongoDB connection is separately required
for live store questions; the demo remains explicitly sample data.

## Explain these distinctions accurately

| Area | What it represents |
|---|---|
| Presentation products and receipts | Explicit sample data, persisted in a separate local SQLite database |
| Favorita explorer | Genuine original Ecuador daily store-family data, 2013-01-01–2017-08-15 |
| SKU forecasting history | 160,600 simulated daily records for 220 sample SKUs; 730 days each |
| Real forecast methods | Naive, moving averages (3/5/7), seasonal naive, fitted exponential smoothing and fitted damped Holt trend |
| Real model selection | Up to five earlier expanding-window validation origins, each at the requested horizon |
| Real error reporting | Separate chronological final test at the same horizon; actual MAE and RMSE |
| Real future estimates | Selected model refitted through the selected source cutoff; dates remain explicit |
| Real forecast uncertainty | Not statistically quantified; no arbitrary confidence score or band |
| Copilot | Conversational project knowledge and read-only analytics tools; live LLM requires a backend API key and successful connection check |

Do not describe the sample SKU histories as actual store sales or as Favorita
item-level records. Favorita has store-family observations rather than this
shop's product SKUs. Real MongoDB data is not touched by presentation mode.

## Formulas you can explain

- Unit profit = selling price − cost price.
- Gross margin = unit profit ÷ selling price × 100.
- Potential inventory profit = stock × unit profit; this is not realized profit.
- Static restocking target = 2 × reorder level; purchase the positive shortfall for products at or below reorder level.
- Actual POS restocking = ceil(max(0, demand over lead + review days + explicit safety stock − (stock + on order − reserved)) / order multiple) × order multiple. It requires an actual SKU, a current daily forecast and explicit assumptions; Favorita cannot generate an operational purchase recommendation. The older sample exercise stays separate.
- MAE = mean absolute difference between test predictions and observed packs.
- WAPE = sum of absolute test errors ÷ sum of observed test packs × 100. It is undefined when the denominator is zero.
- Stockout days are excluded from fitting/error scoring because recorded sales can understate demand. Zero-sales days with available stock remain valid observations.

## Verified

75 Python tests pass, including atomic checkout rollback, concurrent stock
protection, product persistence, accurate money, source isolation, forecast
splits, pagination and exports. The 90 independent full-source Favorita checks
also pass. Node checks cover demo calculations, historical controls and the
regression where an aborted older request could overwrite newer analytics.

Browser checks verified checkout and receipt display, persisted stock after
reload, decimal-price product editing, low-stock alerts, the restocking report,
forecast horizons, search/empty-state recovery, and August 2017/reset filters.
The configured server export endpoint returns the requested forecast horizon
as CSV with an attachment filename and record-count header.

Charts are pinned locally to Chart.js 4.5.1 with its MIT license. Historical
metadata and filtered counts are cached, and selected product histories use a
bounded client cache. The presentation database is separate at
`backend/.analytics-cache/presentation.sqlite3`; restarting the server preserves
sample edits and checkout receipts. The original source files are unchanged.

## Part D validation update

The real fitting pipeline passed 37 new Python tests, with 145 Python tests in
the complete suite and five JavaScript suites. The independent verifier scanned
all 3,000,888 original CSV rows and passed 5,816 assertions across daily 7/14/30,
monthly 1/3/6/12 and weekly 4-period horizons. Results are recorded in
`tests/part_d_results.json`; see `PART_D_REPORT.md` for exact metrics and limits.

The real forecasting UI works without an AI provider key. Live MongoDB/POS
source access remains blocked in the current environment. Do not present a
sample checkout or a Favorita family prediction as a real SKU demand forecast.
