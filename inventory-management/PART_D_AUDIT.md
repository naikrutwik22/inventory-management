# Part D — forecasting audit before implementation

23 November 2026. Recorded before changing forecasting code for Part D.

## Existing implementation

- `backend/forecast_baselines.py` implements two deterministic statistical baselines: last uncensored observation by weekday (`seasonal_naive_7`) and weekday means over eight weeks (`weekday_mean_8weeks`). These calculate real predictions from their input, but their existing input is synthetic SKU practice history.
- `seed_forecasting_data.py` generated 160,600 artificial daily records for 220 sample SKUs. These are not observed operational demand and are not Favorita SKU records.
- `frontend/forecasting.js` fetches precomputed local JSON; it does not train a model or call a real-data forecasting API. The existing forecasting chart alone cannot demonstrate a model fitted to Favorita or operational POS.
- Existing model selection uses an earlier 28-day validation block and a separate 28-day test block. That prevents test leakage in the practice experiment. However, evaluation stays at 28 days when the display horizon changes to 7, 14 or 30 days, so it is not a horizon-matched Part D evaluation.
- MAE and WAPE are calculated in that practice pipeline. RMSE is calculated on demand by Copilot from stored test predictions. There is no multi-model real-data comparison service, optimized smoothing model, rolling-origin validation or operational forecast persistence.
- The legacy `/forecast/category-demand` route formerly returned fixed growth percentages. Part C disabled it with an explicit 503. The synthetic forecast export route works only for the practice files. Neither route is a genuine-source fitted forecasting pipeline.
- Restocking currently uses a threshold rule in shared inventory analytics, or an explicitly synthetic practice forecast. No genuine Favorita family forecast is mapped to operational SKUs, which is the correct separation to preserve.

## Actual data and connectivity

The genuine local Favorita source is available and inspected through its indexed
original CSV repository: **3,000,888 daily observations**, **54 stores**, **33
families**, **2013-01-01 through 2017-08-15**. Actual daily source fields are
`id`, `date`, `store_nbr`, `family`, `sales`, `onpromotion`. Sales are units/weight,
not INR revenue. This source supports store-family daily forecasting and honest
weekly/monthly aggregation. It cannot support current-shop SKU restocking.

The MongoDB audit was attempted read-only. The configured Atlas SRV lookup
raises `ConfigurationError`, with “operation not permitted”. Current collection
counts/schemas cannot be re-verified from this environment. Earlier repository
adapters support `historical_sales` with `month`, `store_nbr`, `family`,
`total_sales`, `total_onpromotion`, and an optional verified daily collection.
Part D must detect the actual available schema at runtime instead of asserting
that the monthly shape currently exists.

Operational product models and the previously audited shared service use
`_id`, `sku`, `name`, `category`, `quantity`, `cost_price`, `unit_price`,
`low_stock_threshold`, `supplier`. Actual sales endpoints record `created_at`,
receipt items (`product_id`/`productId`, `qty`, `price`), invoice totals and
payment fields. Current live POS sufficiency cannot be established without
MongoDB. The separate SQLite presentation database holds labelled sample
products/receipts and must never become the real forecasting source silently.

The prepared Python runtime has no numpy/pandas/scipy/statsmodels. A reproducible
stdlib time-series implementation is appropriate: fitted simple exponential
smoothing and damped Holt trend can estimate smoothing parameters on training
SSE and be compared honestly with naive/moving-average/seasonal baselines.
No SARIMA model is currently justified or claimed.

## Implementation decisions

1. Add a complete real-source preprocessing, fitting and evaluation service with explicit CSV/Mongo/POS adapters; do not overwrite the practice dataset or operational records.
2. Preserve missing observations as unknown. Check source cell completeness before aggregating families/stores or daily observations into weeks/months. Do not manufacture daily observations from monthly totals or zero-fill missing POS days without complete business reporting semantics.
3. Use horizon-sized validation and final-test blocks. Select on validation, report every applicable candidate on the same held-out horizon, and use additional pre-test rolling-origin folds where possible.
4. Fit smoothing parameters on training data only, refit through the final observation for future predictions, report clipping and skipped models, and provide MAE/RMSE directly from actual test residuals.
5. Report uncertainty as not statistically quantified unless a defensible interval method is implemented; never create arbitrary confidence percentages.
6. Favorita forecasts remain external family volume. Only sufficient actual product POS data, matched by persistent product identity, may drive operational purchase recommendations; require explicit lead time/safety/on-order assumptions and disclose missing data.
7. Add backend routes, persistent forecast-run artifacts, a Chart.js UI, validation/error handling, tests and documentation. Mongo-backed runs must fail visibly when MongoDB is unavailable; genuine CSV forecasting can still function independently.
