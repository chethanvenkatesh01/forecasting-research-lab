import unittest

from forecast import assess, last, seasonal_naive, seasonal_drift, run, synthetic


class EvaluationTests(unittest.TestCase):
    def test_perfect_seasonal(self):
        s = [1.0, 4, 7] * 8
        result = assess(s, seasonal_naive, 6, 3, calibration=3)
        self.assertEqual(result.mae, 0)
        self.assertEqual(result.interval_coverage, 1)
        self.assertIsNone(result.mase)

    def test_drift(self):
        self.assertEqual(seasonal_drift([1, 1, 3, 3], 2), 5)

    def test_no_future_access(self):
        observed_lengths = []
        series = list(range(9))
        def method(h, period):
            observed_lengths.append(len(h))
            return h[-1]
        result = assess(series, method, 4, 2, calibration=2)
        self.assertEqual(observed_lengths, [4, 5, 6, 7, 8])
        self.assertEqual(result.mae, 1)

    def test_calibration_requires_prior_residuals(self):
        result = assess([0, 0, 0, 1, 2], last, 3, 2, calibration=2)
        self.assertIsNone(result.interval_coverage)
        self.assertIsNone(result.mean_interval_width)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            assess([0, 1, 2], last, 1, 2)
        with self.assertRaises(ValueError):
            synthetic(2, "unknown")

    def test_repeatability(self):
        self.assertEqual(run(2), run(2))
        self.assertEqual(len(run(2)["rows"]), 24)


if __name__ == "__main__":
    unittest.main()
