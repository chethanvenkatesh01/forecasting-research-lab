import unittest
from census_backtest import (
    HORIZONS, METHODS, SERIES, TEST_START, TEST_END, forecasts,
    load_fixture, observations, evaluate, summarize, phase,
)


class CensusBacktestTests(unittest.TestCase):
    def test_fixture_completeness_and_anchors(self):
        values = load_fixture()
        self.assertEqual(set(values), set(SERIES))
        self.assertTrue(all(len(v) == 372 for v in values.values()))
        self.assertEqual(values["retail_food_services"][0], 179615)
        self.assertEqual(values["apparel"][-1], 24245)
        self.assertEqual(values["nonstore"][-1], 110996)

    def test_constant_series(self):
        for h in HORIZONS:
            self.assertEqual(set(forecasts([10]*24, h).values()), {10})

    def test_seasonal_index_and_linear_drift(self):
        for h in HORIZONS:
            f = forecasts(list(range(1, 25)), h)
            self.assertEqual(f["seasonal_naive"], 12+h)
            self.assertEqual(f["drift_24"], 24+h)

    def test_short_history_and_horizon_rejected(self):
        for history, h in [([1]*23, 1), ([1]*24, 2)]:
            with self.assertRaises(ValueError):
                forecasts(history, h)

    def test_future_values_cannot_affect_first_forecast(self):
        data = [50+i for i in range(TEST_END)]
        changed = data.copy()
        changed[TEST_START+1:] = [999999]*(TEST_END-TEST_START-1)
        n = len(HORIZONS)*len(METHODS)
        self.assertEqual(list(observations(data))[:n], list(observations(changed))[:n])

    def test_phase_boundaries(self):
        self.assertEqual(phase(TEST_START), "2010-2019")
        self.assertEqual(phase(TEST_START+120), "2020-2021")
        self.assertEqual(phase(TEST_START+144), "2022-2024")

    def test_counts_and_equal_support(self):
        result = summarize(evaluate(load_fixture()))
        self.assertEqual(result["observations"], 1116)
        self.assertEqual(result["point_forecasts"], 10800)
        self.assertEqual(result["cells"], 36)
        self.assertEqual(len(result["results"]), 180)
        self.assertEqual({p: len([r for r in result["results"] if r["phase"] == p]) for p in result["phase_summary"]}, {p:60 for p in result["phase_summary"]})
        for r in result["results"]:
            self.assertEqual(r["n"], {"2010-2019":120, "2020-2021":24, "2022-2024":36}[r["phase"]])
            if r["method"] == "last_value":
                self.assertEqual(r["relative_mae_vs_last_value"], 1.0)


if __name__ == "__main__":
    unittest.main()
