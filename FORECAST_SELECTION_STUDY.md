# Experiment 03 — Forecast selection and interval failure under temporal shift

This study extends the earlier three-series baseline experiment to seven published monthly retail categories and adds validation-selected classical and learned methods. It asks whether validation-selected models remain useful under later changes, and whether empirical intervals maintain calibration.

## Data and methods

2,604 nominal monthly seasonally adjusted Census observations across seven categories, January 1994–December 2024. The frozen [data fixture](data/census_categories.json) records agency, units, retrieval date, original source URLs and complete integer monthly rows. Apparel and nonstore values were carried from Experiment 02; the five other series were retrieved from the official Census text tables on 29 December 2026. Independent review retrieved all seven official source series again and matched all 2,604 values. Fixture SHA-256: `86bfe540104348f7d7527116288b12be2520827d4584b2ccadfe5bb6c62f28a0`. Census [open-data policy](https://www.census.gov/topics/research/research-transparency-public-access/open-data.html) and [citation guidance](https://www.census.gov/about/policies/citation.html) apply; original code and analysis are MIT-licensed, not the government data itself.

The [fixed pre-scoring protocol](FORECAST_SELECTION_PROTOCOL.md) uses 2010–2013 validation targets, a 2014 tuning/evaluation-target embargo (matured training observations still eligible), and identical 2015–2024 target months for horizons 1, 3, 6 and 12. Every test origin is strictly after the last tuning target. Validation selects Holt smoothing parameters and ridge penalties from fixed grids per series and horizon, minimizing validation absolute error; test targets never tune these hyperparameters. Direct ridge regressions use lagged log changes and recent volatility; centered feature scaling and regression statistics include only training targets observed by the forecast origin. All models forecast from the actually observed prefix.

The nominal 90% log-residual intervals use the last 24–36 eligible post-validation residuals, only after their targets have matured at the forecast origin. The model-specific interval is not guaranteed to achieve nominal coverage under serial dependence and structural breaks. Eligible interval warm-up length differs by horizon. Relative interval score penalizes width and misses, divided by absolute actual sales; coverage alone is not a measure of usefulness.

## Results

20,160 actual model forecasts; 15,372 eligible empirical intervals; 12 capped model log-ratio predictions. The detailed fixture lists every series/horizon/period/method score and chosen hyperparameters. Macro MAE ratios equally weight the 28 category × horizon cells in each historical period. A ratio below one beats last-value in that descriptive aggregate. Coverage is the equally weighted mean of eligible cell-level coverages. These are dependent comparisons, not statistical significance claims.

| Method | 2015–2019 MAE ratio | 2020–2021 | 2022–2024 |
| --- | ---: | ---: | ---: |
| Last value | 1.000 | 1.000 | 1.000 |
| Seasonal naive | 2.501 | 2.046 | 2.373 |
| Trailing mean | 1.105 | 1.109 | 1.101 |
| 24-month drift | 0.885 | 1.055 | 1.309 |
| Damped Holt | 0.891 | 1.085 | 0.975 |
| Direct ridge | 0.852 | 1.050 | 1.228 |

| Method | 2015–2019 coverage | 2020–2021 | 2022–2024 |
| --- | ---: | ---: | ---: |
| Last value | 90.7% | 67.7% | 99.3% |
| Seasonal naive | 93.4% | 56.7% | 99.6% |
| Trailing mean | 90.3% | 63.7% | 99.0% |
| 24-month drift | 90.0% | 67.4% | 99.6% |
| Damped Holt | 89.2% | 64.1% | 99.7% |
| Direct ridge | 88.4% | 67.1% | 99.6% |

Direct ridge had about 14.8% lower macro MAE than last-value in 2015–2019, but 5.0% and 22.8% higher in the two later periods. Damped Holt had the lowest macro ratio in 2022–2024 (0.975); last-value had the lowest ratio for 2020–2021. All methods undercovered during 2020–2021, then overcovered in 2022–2024. The intervals were generally wider or incurred larger interval-score penalties; e.g. last-value macro relative interval score 0.132, 2.922, 0.658 in the three phases. A model can have lower point forecast error yet worse interval scores.

## Reproduce

Python 3.10+, standard library only.

```bash
python -m unittest -v
python forecast_selection.py
python forecast_selection.py --summary-only
python verify_forecast_selection.py
```

Nine new regression tests passed. Independent review perturbed all future values at a mid-test cutoff and confirmed prior-origin point predictions, interval endpoints, calibration counts and clipping indicators were unchanged for all four horizons. That establishes a bounded computational leakage check, not genuine real-time availability of revised observations.

## Limitations

Census files are a retrospective, revised and seasonally adjusted vintage, not exact historical as-of releases. Later revision and seasonal-adjustment information may enter the fixture. Nominal revenue is not product unit demand. The seven categories and overlapping forecast horizons share economic shocks and are dependent, no formal ranking or causal inference follows. Limited hyperparameter grids and 60-month Holt window are design choices, not exhaustive optimization. The comparison is not a foundation-model benchmark: no Chronos, TimesFM, proprietary models or customer results were executed or claimed. No public source other than identified Census data is redistributed.

All code, tests and analysis are independent original work; neither sensitive inputs nor commercial system evidence are used.
