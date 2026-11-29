# Part D — real demand forecasting and intelligent restocking

23 November 2026. The baseline audit was written first in `PART_D_AUDIT.md`.
This report documents the final real-data module, not the older synthetic SKU
exercise. No AI API key is needed for local statistical model fitting.

## Implemented scope

| Requirement | Implementation |
|---|---|
| Actual data | Genuine original Favorita CSV, runtime-inspected Favorita MongoDB daily/monthly repositories, and actual operational POS adapter |
| Reusable preparation | Date parsing, calendar order, finite non-negative observations, explicit duplicates, missing/zero distinctions, source-cell completeness, weekly/monthly aggregation and quality diagnostics |
| Multiple models | Naive, moving average windows 3/5/7, seasonal naive, training-fitted simple exponential smoothing and damped Holt trend: seven candidate configurations |
| Valid evaluation | Earlier expanding-origin validation blocks choose the model; a later, separate final test uses the requested forecast horizon for every candidate |
| Accuracy | Actual MAE/RMSE, units, entity, training/test dates, target counts, horizon and granularity for every applicable model |
| Future predictions | Selected model refitted through the historical cutoff; explicit future period start/end dates and non-negative clipping |
| Uncertainty | Explicitly not statistically quantified; no arbitrary confidence score or interval |
| Restocking | Actual SKU daily forecast + current stock + explicit lead/review/safety/on-order/reserved assumptions; unavailable without sufficient or current data |
| Frontend | Source/entity/date/granularity/horizon controls, preparation options, actual/future and untouched-test Chart.js charts, comparison table, quality details, saved runs and CSV exports |
| Persistence | Genuine-CSV reports in a separate local SQLite store; connected Mongo/POS reports in a separate `demand_forecast_runs` collection |
| Copilot | Genuine daily Favorita/POS forecasting uses this same service; practice data must be explicitly requested and stays separate |

The older practice catalogue and synthetic histories are preserved in a separate
collapsed section. Their existing 28-day experiment is not substituted for any
Part D fitting, evaluation or real-source report. The obsolete static category
endpoint returns 410 and directs clients to `POST /forecast/run`.

## Source contracts and honest granularity

The genuine CSV contains **3,000,888 daily store-family observations**, spanning
2013-01-01–2017-08-15, with 54 stores and 33 families. The default example is
store 1 / GROCERY I. Its source contains 1,684 observed daily rows over 1,688
calendar days. Four missing calendar records remain unknown; no store closure
or zero-sale interpretation is assumed.

Daily data supports daily, full Monday–Sunday weeks, or full calendar months.
A missing required native day or store-family cell makes an aggregate unknown,
not a smaller partial total. Partial boundary weeks/months are excluded, with
their dates and reasons reported. Chart dates are period starts; actual calendar
end dates are also included in reports and forecast CSVs. Thus the monthly
example excludes partial August 2017, fits through 31 July and predicts August
onward; it does not claim to start from today's date.

MongoDB repositories detect a supported genuine daily collection or the actual
stored monthly shape at runtime. Monthly-only data permits monthly forecasting
only. Because monthly records do not record boundary-month completeness, their
first/last source months are conservatively excluded. Interior monthly totals
cannot be audited for missing individual days without daily coverage metadata;
that information is not reconstructed or invented.

POS uses `sales` receipts, excludes `is_demo: true`, parses `created_at` and
aggregates `items.qty` by Asia/Kolkata date. Actual products/categories match
persistent product IDs, not Favorita families or product names. Missing POS
product/date records remain unknown by default. An explicit complete-ledger
confirmation permits zero-fill only when the user confirms all transactions and
product availability for the selected range. This is an assumption, not proof
that the ledger is complete. Today's ongoing day is excluded from training.
Sales may understate latent demand during stockouts; no unavailable stockout
history or lost-demand adjustment is invented.

Favorita duplicate identities are store/family/native-period keys: default
behavior blocks ambiguous duplicates; explicit additive mode sums the recorded
rows and discloses the count. Distinct POS receipt lines are additive sales,
not duplicates merely because they share a product and day. MongoDB record IDs
are unique. No records are silently deleted from any source.

## Fitting and evaluation methodology

The standard-library implementation follows the component equations of simple
exponential smoothing and additive damped Holt trend. Alpha is searched over
0.05, 0.1, 0.2, 0.35, 0.5, 0.65, 0.8, 0.95, 1. Holt additionally searches beta
over 0, 0.05, 0.15, 0.3, 0.5, 0.8, 1 and phi over 0.8, 0.9, 0.98, 1. Initial
states use only the first training observations. Each fit minimizes one-step
training SSE over this finite grid; a global continuous optimum is not claimed.
There is no numerical-optimizer convergence claim. Non-finite/failed candidate
fits are rejected and their reason is shown.

Moving-average window choice is part of validation: the 3/5/7 configurations
compete separately. Each fixed-origin average remains constant over its future
horizon; it is not updated using holdout actuals. Seasonal naive uses 7 daily,
52 weekly or 12 monthly periods, and requires two seasonal cycles at every
validation origin. A seasonal structure is a candidate calendar assumption,
not a claim that it is the true source of all demand variation. SES can produce
a flat future curve because it is a fitted level model; a flat forecast is not
evidence of hardcoded future values.

For requested horizon H, reserve the latest H calendar periods as final test.
Construct up to five earlier, non-overlapping, expanding-origin validation
blocks, each forecasting H periods at once. An origin requires adequate earlier
history and at least 80% observed coverage. Validation blocks are skipped only
for data availability before any model error is computed; skipped dates/reasons
are reported. The final test is never moved or cherry-picked for good errors.
Every applicable candidate uses identical target dates and missing-value masks.

Minimum initial histories are 28 daily, 16 weekly or 12 monthly observations;
two seasonal cycles are required when history permits a comparable seasonal
candidate. A separate horizon-sized validation and horizon-sized final test are
mandatory. Insufficient selections return HTTP 422 with actual quality and
required-length diagnostics. Short test horizons and limited validation origins
are explicitly weak evidence of future reliability.

Model choice minimizes pooled validation MAE by default (RMSE is selectable).
Exact ties prefer simpler models. Test results never change the chosen model.
Every candidate is then fitted on pre-test history and evaluated on the same
untouched test. If the selected model loses to naive on that final test, the
report says so; it does not retrospectively select another model.

MAE = mean absolute error; RMSE = square root of mean squared error. Both use
actual held-out observations, with no imputed labels or training residuals.
Unknown targets are excluded identically for all models and their counts are
shown. All negative forecasts are clipped to zero before evaluation and future
reporting, with clipping counts in fit details.

Missing-period imputation, when explicitly selected, is causal: a missing
training value uses an earlier equivalent season, or the last earlier value
when no season exists. It never uses later observations. The stored actual
series keeps its gaps. Outliers are inspected using 3×IQR bounds and preserved
by default. Optional capping computes bounds inside each training fold, excludes
missing labels from training error and leaves validation/test actuals untouched.

No statistical prediction intervals have been validated, so lower/upper fields
are null and the UI states that uncertainty is not statistically quantified.
Historical model accuracy, data completeness and future uncertainty remain
separate. SARIMA was not added merely for its name: additional complexity has
not been justified or independently validated for this project selection.

Method references: Hyndman and Athanasopoulos, *Forecasting: Principles and
Practice*, [exponential smoothing](https://otexts.com/fpp3/exponential-smoothing.html)
and [evaluation and time-series cross-validation](https://otexts.com/fpp3/toolbox.html).

## Verified genuine-data results

These are computed results for original Favorita store 1 / GROCERY I, not
constants in the forecasting code. Changing source, filter, history or horizon
refits and re-evaluates the candidates.

| Granularity / horizon | Validation-selected model | Final MAE | Final RMSE | Observed test periods |
|---|---|---:|---:|---:|
| Daily / 7 | Seasonal naive | 517.8571 | 678.2794 | 7 |
| Daily / 14 | Seasonal naive | 385.7857 | 508.7384 | 14 |
| Daily / 30 | Fitted exponential smoothing | 474.3790 | 661.7004 | 30 |
| Monthly / 1 | Moving average 3 | 1801.6667 | 1801.6667 | 1 |
| Monthly / 3 | Moving average 7 | 4708.0952 | 5410.0270 | 3 |
| Monthly / 6 | Naive | 5064.8333 | 5877.6264 | 6 |
| Monthly / 12 | Fitted damped Holt trend | 5531.2237 | 7035.4518 | 11 of 12 |
| Weekly / 4 | Fitted damped Holt trend | 1813.7552 | 2236.7850 | 4 |

Metrics have the units of the selected period's sales volume. They cannot be
compared directly between daily/monthly aggregations or converted to a confidence
percentage. The 12-month experiment has one validation origin and an unknown
December test target, so its evidence is limited. The 30-day experiment predicts
2017-08-16–2017-09-14 after fitting through 2017-08-15; it is a historical
experiment, not a 2026 operational forecast.

## Operational restocking rule

Only a single actual operational product can receive a demand-based purchase
recommendation. Require daily forecasts beginning today, valid current stock,
explicit lead time and safety stock, and a horizon covering lead + review days.
Historical/stale predictions, category/family aggregates, unknown stock and
unsupported horizons return a clear unavailable reason.

Inventory position = stock + on order − reserved.

Suggested purchase = ceil(max(0, forecast over lead + review days + explicit
safety stock − inventory position) / order multiple) × order multiple.

Cost uses actual stored `cost_price` where present; otherwise estimated purchase
cost stays unavailable. On-order, reserved, lead/review, safety and ordering
multiple values are user-entered assumptions, not claimed purchase-order facts.
A product's weight/pack description is never interpreted as an order multiple.
Recommendations are advisory; forecasting never creates an order or changes
stock. Favorita cannot produce operational SKU recommendations.

## API, storage and reuse

- `GET /forecast/metadata?source=favorita_csv|favorita_mongo|pos`
- `POST /forecast/run` with typed source/entity/date/granularity/horizon/settings.
- `GET /forecast/runs?storage=local|mongo` returns the latest 20 saved summaries.
- `GET /forecast/runs/{id}?storage=local|mongo`
- `GET /forecast/runs/{id}/export.csv?storage=local|mongo&kind=future|test|models`

Daily horizons are 1–90, weekly 1–26, monthly 1–12. Standard UI presets are daily
7/14/30 and monthly 1/3/6/12. Run artifacts include source, request, data hash,
quality, period ranges, fitting parameters, comparison, test predictions and
future estimates. A content fingerprint checks actual input history and stock
assumptions before reusing a fit. The UI offers request cancellation with stale
response protection. Stopping browser waiting does not claim to cancel a CPU
fit that has already started on the server.

Genuine-CSV runs persist only in `.analytics-cache/demand-forecast-runs.sqlite3`.
Mongo/POS runs use only the separate `demand_forecast_runs` collection; storage
failure is visible and does not silently select another storage. Protected
products, receipts and historical source collections are never modified.
Other stores can use the same operational receipt/product schema and pipeline;
source adapters are separate from fitting and evaluation. Ledger completeness
and sufficient history must still be established for each new store/product.

## Validation and remaining limitation

**145 Python tests and five JavaScript suites pass.** The new 37 Python tests
cover exact baseline arithmetic, fitted trend recovery, horizon matching,
selection/test-leakage prevention, training-only treatment, missing targets,
monthly/day separation, actual CSV cell completeness, POS adapter identity/time
rules, persistence/exports, sanitized failures and current-stock purchase math.
The frontend test exercises the actual shared Chart.js helper, visible lines,
null gaps, escaping, exports, correct source capture, cancellation and
insufficiency diagnostics.

`tests/verify_real_forecasting.py` independently scanned all **3,000,888** raw
CSV rows and passed **5,816 assertions**. It reconciles every prepared series
against raw daily/weekly/monthly totals, independently recomputes held-out
errors, checks naive/moving-average predictions, future constraints, persisted
runs and CSVs across eight horizons, and verifies genuine Copilot integration.
The presentation inventory remained 220 sample products / 1,501 sample receipts.
Machine-readable evidence is `tests/part_d_results.json`.

Browser checks verified real daily/monthly fits, matching horizon scores,
charts, the missing-operational-source error with no fallback, and insufficient
history diagnostics. The saved preview is `docs/demand-forecasting-ready.jpg`. The earlier synthetic practice remains separate.

**Live Atlas access remains unavailable:** the existing SRV lookup is denied
with `ConfigurationError` / “operation not permitted”. The genuine CSV path is
fully exercised. Actual POS fitting and MongoDB writes are implemented and
fixture/contract tested, but live-store forecasts and successful Atlas forecast
persistence cannot be claimed until connectivity is restored and the real
collection history passes sufficiency checks. No synthetic receipts were
inserted to imitate live verification.
