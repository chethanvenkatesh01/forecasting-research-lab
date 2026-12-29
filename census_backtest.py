"""Historical aggregate retail forecasting: transparent, fixed rolling-origin baselines."""
import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
HORIZONS = (1, 3, 6, 12)
METHODS = ("last_value", "mean_3", "seasonal_naive", "drift_24", "damped_ols_24")
START_YEAR = 1994
TEST_START = (2010 - START_YEAR) * 12
TEST_END = (2025 - START_YEAR) * 12
SERIES = ("retail_food_services", "apparel", "nonstore")


def load_fixture(path=ROOT / "data" / "census_retail_1994_2024.json"):
    fixture = json.loads(Path(path).read_text(encoding="utf-8"))
    if fixture["start"] != "1994-01" or fixture["end"] != "2024-12":
        raise ValueError("unexpected fixture date range")
    if set(fixture["series"]) != set(SERIES):
        raise ValueError("unexpected series")
    result = {}
    for series in SERIES:
        rows = fixture["series"][series]["annual_rows"]
        if [row[0] for row in rows] != list(range(1994, 2025)):
            raise ValueError(f"incomplete or disordered dates for {series}")
        if any(len(row[1]) != 12 or any(type(x) is not int or x <= 0 for x in row[1]) for row in rows):
            raise ValueError(f"invalid monthly observations for {series}")
        result[series] = [x for _, months in rows for x in months]
    return result


def forecasts(history, horizon):
    """Only an observed prefix is accepted. Horizon h targets h months after its last value."""
    if horizon not in HORIZONS or len(history) < 24:
        raise ValueError("unsupported horizon or insufficient history")
    last = history[-1]
    window = history[-24:]
    slope = (window[-1] - window[0]) / 23
    xs = range(24)
    xbar = 11.5
    ybar = mean(window)
    beta = sum((x - xbar) * (y - ybar) for x, y in zip(xs, window)) / sum((x - xbar)**2 for x in xs)
    damped = sum(0.8**step for step in range(1, horizon + 1))
    return {
        "last_value": last,
        "mean_3": mean(history[-3:]),
        "seasonal_naive": history[-(13 - horizon)],
        "drift_24": max(0.0, last + horizon * slope),
        "damped_ols_24": max(0.0, ybar + beta * (23 - xbar + damped)),
    }


def phase(target):
    year = START_YEAR + target // 12
    if 2010 <= year <= 2019:
        return "2010-2019"
    if 2020 <= year <= 2021:
        return "2020-2021"
    if 2022 <= year <= 2024:
        return "2022-2024"
    raise ValueError("outside evaluation period")


def observations(values):
    """Target dates are held fixed across models and horizons; no target exposure."""
    if len(values) != TEST_END:
        raise ValueError("unexpected length")
    for target in range(TEST_START, TEST_END):
        for horizon in HORIZONS:
            origin = target - horizon
            predicted = forecasts(values[:origin+1], horizon)
            for method, value in predicted.items():
                yield phase(target), horizon, method, values[target] - value


def evaluate(series):
    out = []
    for name in SERIES:
        values = series[name]
        # Scale uses only the initial period; denominator fixed across all cells for a series.
        scale = mean(abs(b - a) for a, b in zip(values[:TEST_START-1], values[1:TEST_START]))
        if scale <= 0:
            raise ValueError("zero initial-history difference scale")
        groups = defaultdict(list)
        for p, h, m, err in observations(values):
            groups[p, h, m].append(err)
        for p, h, m in sorted(groups):
            errors = groups[p, h, m]
            mae = mean(map(abs, errors))
            naive_mae = mean(map(abs, groups[p, h, "last_value"]))
            out.append(dict(series=name, phase=p, horizon=h, method=m, n=len(errors),
                            mae=round(mae, 6), rmse=round(math.sqrt(mean(e*e for e in errors)), 6),
                            mean_error_actual_minus_forecast=round(mean(errors), 6),
                            mase_initial_lag1=round(mae/scale, 6),
                            relative_mae_vs_last_value=round(mae/naive_mae, 6) if naive_mae else None))
    return out


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["phase"], row["series"], row["horizon"]].append(row)
    summary = {}
    for phase_name in sorted({x["phase"] for x in rows}):
        cells = [v for (p, _, _), v in groups.items() if p == phase_name]
        methods = {}
        for method in METHODS:
            ratios = [r["relative_mae_vs_last_value"] for cell in cells for r in cell if r["method"] == method]
            # All data here have nonzero last-value MAE, but preserve null rather than divide by zero.
            usable = [r for r in ratios if r is not None]
            methods[method] = {
                "macro_mean_relative_mae": round(mean(usable), 6) if usable else None,
                "winning_cells_including_ties": sum(any(r["method"] == method and r["mae"] == min(x["mae"] for x in cell) for r in cell) for cell in cells),
            }
        summary[phase_name] = {"cells": len(cells), "methods": methods}
    return {"observations": len(SERIES)*TEST_END, "point_forecasts": sum(r["n"] for r in rows),
            "cells": len(groups), "phase_summary": summary, "results": rows}


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--summary-only", action="store_true")
    args = a.parse_args()
    result = summarize(evaluate(load_fixture()))
    if args.summary_only:
        result.pop("results")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
