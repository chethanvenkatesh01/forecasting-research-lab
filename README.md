# Forecasting Research Lab

**Experiment 01 · Rolling-origin baselines, distribution shift and interval calibration**

This standard-library experiment compares four elementary forecasts under three independently generated time-series regimes. It is designed as a transparent baseline suite, not a claim of frontier forecasting performance.

## Reproduce

Python 3.10+; no external packages or datasets.

```bash
python -m unittest -v
python forecast.py
python forecast.py --seeds 30 --first-seed 700
```

## Design

Each of the three regimes contains 30 seeded series, 160 observations per series, with 56 observations of initial history and 104 single-step forecast origins. Each forecast only receives the prefix available at its origin. The methods are last value, seasonal naive (period 7), moving average (last 7 points), and seasonally adjusted prior-week drift. The scenarios are seasonal with trend, a level shift of +23 at index 100, and intermittent demand with zero inflation and exponentially distributed nonzero observations.

The evaluation covers 360 method-series combinations and 37,440 point forecasts. MAE, RMSE, bias and MASE are computed per series; MASE uses the initial period's seasonal-naive difference scale and is undefined when the scale is zero.

At each later origin, the absolute residual quantile from the prior 24 forecasts sets a symmetric empirical 90% target interval. Coverage and width are measured on subsequent observations. There is no guarantee of conformal coverage under serial dependence or structural change. Intervals may extend below zero.

## Results

Values averaged across the 30 seeded series for each scenario-method pair. Lower MAE and RMSE are preferable; empirical coverage should be interpreted jointly with width, not optimized alone. Full per-series output is reproducible from the CLI; [summary.json](summary.json) records the observed aggregate.

| Regime | Method | Mean MAE | Mean RMSE | Interval coverage | Width |
| --- | --- | ---: | ---: | ---: | ---: |
| seasonal | naive | 6.355 | 7.530 | 88.5% | 23.78 |
| seasonal | seasonal_naive | 3.407 | 4.222 | 87.9% | 13.64 |
| seasonal | moving_average | 6.743 | 7.811 | 89.1% | 23.93 |
| seasonal | seasonal_drift | 3.775 | 4.690 | 89.0% | 15.00 |
| level_shift | naive | 6.558 | 7.925 | 88.3% | 24.42 |
| level_shift | seasonal_naive | 4.806 | 7.544 | 85.2% | 25.60 |
| level_shift | moving_average | 7.233 | 8.829 | 89.2% | 25.86 |
| level_shift | seasonal_drift | 5.128 | 7.212 | 86.5% | 24.15 |
| intermittent | naive | 4.556 | 9.630 | 89.0% | 29.34 |
| intermittent | seasonal_naive | 4.479 | 9.456 | 88.6% | 30.58 |
| intermittent | moving_average | 4.159 | 7.181 | 88.5% | 16.78 |
| intermittent | seasonal_drift | 5.308 | 10.181 | 86.8% | 32.41 |

Seasonal naïve is strongest by mean MAE in the first two regimes, while moving average performs better by mean MAE on the intermittent series. The more elaborate seasonal drift is not uniformly better. For the level-shift regime, seasonal naive's empirical interval coverage falls below 90%. These comparisons highlight baseline strength and calibration risk, not a universal model ranking.

## Limitations

All series are synthetic and independent across seeds; the experiments are not enterprise or customer benchmarks. The chosen generating processes favour or disadvantage particular methods. Period and window sizes are fixed by design, not tuned against the evaluation segment. There are no learned models, multi-step forecasts, covariates, temporal cross-series dependencies or formal uncertainty estimates around the summary. Extension to public real-world datasets is provided in Experiment 02 below; Croston-type intermittent methods and modern learned baselines remain future work.

Six local regression tests passed on Python 3.14.2, testing chronological exposure, interval calibration separation, exact seasonal behavior, invalid input and determinism.

## Experiment 02 · Historical U.S. retail sales

[Data provenance](DATA_PROVENANCE.md) · [Frozen source fixture](data/census_retail_1994_2024.json) · [Verified summary](census_summary.json)

This independent retrospective study tests five simple, fixed baselines across three U.S. Census Bureau seasonally adjusted monthly aggregate sales series (retail and food services, clothing and accessories, and nonstore retail). The frozen extract has 1,116 observations from January 1994 through December 2024. The evaluation targets January 2010 through December 2024 at horizons 1, 3, 6 and 12 months, with the exact same target dates for every method and horizon. Each method receives only the prefix through its forecast origin.

```bash
python census_backtest.py --summary-only
python census_backtest.py
python -m unittest -v
```

Methods are last observed value, trailing-three mean, seasonal naive, 24-month endpoint drift and a 24-month least-squares level/trend forecast with fixed 0.8 trend damping. All windows and methods are fixed for this experiment; there is no tuning against target errors. The 10,800 point forecasts cover 36 series × period × horizon cells, each scored for absolute error, RMSE, signed bias, initial lag-one MASE and MAE relative to last-value. The table below equally weights the 12 cell-level relative MAE values per period. Lower is better; 1.0 denotes parity with last-value.

| Method | 2010–2019 | 2020–2021 | 2022–2024 |
| --- | ---: | ---: | ---: |
| last_value | 1.000 | 1.000 | 1.000 |
| mean_3 | 1.146 | 1.143 | 1.065 |
| seasonal_naive | 2.860 | 2.335 | 2.340 |
| drift_24 | 0.798 | 0.989 | 1.381 |
| damped_ols_24 | 1.025 | 1.379 | 1.759 |

Endpoint drift had roughly 20.2% lower macro relative MAE than last-value for 2010–2019; the gap narrowed to 1.1% for 2020–2021 and reversed to 38.1% higher for 2022–2024. Last-value had lower macro relative MAE than the other tested baselines in 2022–2024. These are retrospective descriptive comparisons, not statistical significance claims or a recommended forecasting policy.

The public extract is the revised, seasonally adjusted vintage available at retrieval, not a collection of point-in-time vintages. Thus the computation is chronological given the fixture but is **not** a real-time vintage-correct backtest: revisions and seasonal adjustment may embody later information. Period boundaries are descriptive historical groupings, not independently randomized treatments; rolling errors, horizons, and overlapping aggregate categories are dependent. Sales are nominal revenue, not unit demand; no causal inference, learned model, uncertainty interval, or enterprise performance claim is made. Seven additional regression tests cover fixture anchors, dates, method behavior, chronological isolation and evaluation counts.

## Provenance

Original clean-room implementation of elementary forecasting and evaluation methods. Synthetic data generated from a documented seed. Python standard library only.

## Experiment 03 · Temporally validated forecasting and empirical intervals

[Protocol](FORECAST_SELECTION_PROTOCOL.md) · [Study and results](FORECAST_SELECTION_STUDY.md) · [Result fixture](forecast_selection_results.json)

Seven public Census categories, 2,604 historical observations, 20,160 point forecasts and 15,372 eligible interval forecasts. Validation targets 2010–2013 select only Holt and direct ridge hyperparameters; an evaluation-target embargo in 2014 ensures all 2015–2024 test forecast origins follow tuning. Four baseline comparisons and explicit calibration maturity reveal changing performance across periods. No public LLM or foundation model was executed; the data are revised historical vintage and the results are descriptive.

```bash
python forecast_selection.py --summary-only
python verify_forecast_selection.py
```

