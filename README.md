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

All series are synthetic and independent across seeds; the experiments are not enterprise or customer benchmarks. The chosen generating processes favour or disadvantage particular methods. Period and window sizes are fixed by design, not tuned against the evaluation segment. There are no learned models, multi-step forecasts, covariates, temporal cross-series dependencies or formal uncertainty estimates around the summary. Extension to public real-world datasets, Croston-type intermittent methods and modern learned baselines belongs to future experiments.

Six local regression tests passed on Python 3.14.2, testing chronological exposure, interval calibration separation, exact seasonal behavior, invalid input and determinism.

## Provenance

Original clean-room implementation of elementary forecasting and evaluation methods. Synthetic data generated from a documented seed. Python standard library only.
