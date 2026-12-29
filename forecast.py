"""Reproducible rolling-origin comparison of simple forecasting baselines."""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics as stats
from dataclasses import asdict, dataclass
from typing import Callable, Sequence


History = Sequence[float]
Method = Callable[[History, int], float]


def last(history: History, period: int) -> float:
    return history[-1]


def seasonal_naive(history: History, period: int) -> float:
    return history[-period] if len(history) >= period else last(history, period)


def moving_average(history: History, period: int) -> float:
    return stats.mean(history[-period:])


def seasonal_drift(history: History, period: int) -> float:
    if len(history) < 2 * period:
        return seasonal_naive(history, period)
    return max(0.0, history[-period] + stats.mean(
        x - y for x, y in zip(history[-period:], history[-2*period:-period])))


METHODS: dict[str, Method] = {
    "naive": last,
    "seasonal_naive": seasonal_naive,
    "moving_average": moving_average,
    "seasonal_drift": seasonal_drift,
}


@dataclass(frozen=True)
class Scores:
    origins: int
    mae: float
    rmse: float
    bias: float
    mase: float | None
    interval_coverage: float | None
    mean_interval_width: float | None


def qtile(values: Sequence[float], p: float) -> float:
    if not values or not 0 < p <= 1:
        raise ValueError("invalid quantile")
    return sorted(values)[math.ceil(len(values) * p) - 1]


def assess(series: History, method: Method, warmup: int, period: int,
           calibration: int = 24, alpha: float = .1) -> Scores:
    if not 0 < alpha < 1 or period < 1 or calibration < 1:
        raise ValueError("invalid evaluation settings")
    if not period < warmup < len(series):
        raise ValueError("warmup must exceed period and precede final observation")
    if any(not math.isfinite(x) for x in series):
        raise ValueError("series must be finite")

    # MASE scaling is fixed to the pre-evaluation training segment.
    scale = stats.mean(abs(series[i] - series[i - period])
                       for i in range(period, warmup))
    errors: list[float] = []
    calibration_history: list[float] = []
    covers: list[bool] = []
    widths: list[float] = []
    for t in range(warmup, len(series)):
        prediction = method(series[:t], period)
        if not math.isfinite(prediction):
            raise ValueError("forecast must be finite")
        # Score an interval against the next observation using only residuals
        # observed before this origin. This is an empirical, not guaranteed
        # conformal interval for dependent time series.
        if len(calibration_history) >= calibration:
            radius = qtile(calibration_history[-calibration:], 1 - alpha)
            covers.append(abs(series[t] - prediction) <= radius)
            widths.append(2 * radius)
        error = prediction - series[t]
        errors.append(error)
        calibration_history.append(abs(error))

    n = len(errors)
    mae = stats.mean(abs(x) for x in errors)
    return Scores(n, mae, math.sqrt(stats.mean(x*x for x in errors)),
                  stats.mean(errors), mae / scale if scale else None,
                  stats.mean(covers) if covers else None,
                  stats.mean(widths) if widths else None)


def synthetic(seed: int, regime: str, n: int = 160, period: int = 7) -> list[float]:
    if regime not in {"seasonal", "level_shift", "intermittent"} or n < 1 or period < 1:
        raise ValueError("unknown regime or invalid dimensions")
    rng = random.Random(seed)
    result = []
    for t in range(n):
        if regime == "intermittent":
            v = rng.expovariate(1/12) if rng.random() < .22 else 0
        else:
            seasonal = 10 * math.sin(2 * math.pi * t / period)
            shift = 23 if regime == "level_shift" and t >= 100 else 0
            v = 30 + .12 * t + seasonal + shift + rng.gauss(0, 3)
        result.append(max(0, round(v, 5)))
    return result


def run(seeds: int = 30, first_seed: int = 700) -> dict:
    if seeds < 1:
        raise ValueError("at least one seed required")
    rows = []
    for regime in ("seasonal", "level_shift", "intermittent"):
        for seed in range(first_seed, first_seed + seeds):
            series = synthetic(seed, regime)
            for name, fn in METHODS.items():
                rows.append({"regime": regime, "seed": seed, "method": name,
                             **asdict(assess(series, fn, warmup=56, period=7))})
    summaries = []
    for regime in ("seasonal", "level_shift", "intermittent"):
        for name in METHODS:
            group = [r for r in rows if r["regime"] == regime and r["method"] == name]
            values = [r["mae"] for r in group]
            summaries.append({"regime": regime, "method": name,
                              "mean_mae": stats.mean(values), "median_mae": stats.median(values),
                              "mean_rmse": stats.mean(r["rmse"] for r in group),
                              "mean_coverage": stats.mean(r["interval_coverage"] for r in group),
                              "mean_interval_width": stats.mean(r["mean_interval_width"] for r in group)})
    return {"seeds": seeds, "first_seed": first_seed, "series_length": 160,
            "warmup": 56, "period": 7, "interval_window": 24, "target_coverage": .9,
            "summary": summaries, "rows": rows}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seeds", type=int, default=30)
    p.add_argument("--first-seed", type=int, default=700)
    a = p.parse_args()
    print(json.dumps(run(a.seeds, a.first_seed), indent=2, allow_nan=False))
