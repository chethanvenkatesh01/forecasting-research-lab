import math
import unittest
from forecast_selection import (
    HORIZONS, TEST_START, TEST_END, VALID_END, KEYS, RidgeHistory,
    baseline, calendar_evaluation, empirical_radius, features, holt, load_fixture, linear_solve, score,
)

class ForecastSelectionTests(unittest.TestCase):
    def test_fixture(self):
        d=load_fixture()
        self.assertEqual(set(d),set(KEYS))
        self.assertTrue(all(len(v)==372 for v in d.values()))
        self.assertEqual(d["furniture"][0],4420)
        self.assertEqual(d["grocery"][-1],75296)
    def test_solve(self):
        self.assertEqual(linear_solve([[2,1],[1,2]],[3,3]),[1.0,1.0])
    def test_constant(self):
        y=[200]*100
        for h in HORIZONS:
            self.assertTrue(all(v==200 for v in baseline(y,h).values()))
            self.assertAlmostEqual(holt(y,h,(.5,.1))[0],200)
            r=RidgeHistory(y,h); r.advance(99)
            self.assertAlmostEqual(r.predict(99,.01)[0],200)
    def test_training_maturity(self):
        a=[100+i for i in range(100)]
        b=a[:80]+[200000]*20
        r,s=RidgeHistory(a,6),RidgeHistory(b,6)
        r.advance(79); s.advance(79)
        self.assertEqual(r.last,73)
        self.assertEqual(r.predict(79,.1),s.predict(79,.1))
        with self.assertRaises(ValueError): r.predict(80,.1)
        with self.assertRaises(ValueError): r.advance(78)
    def test_horizon_index(self):
        x=list(range(1,101))
        for h in HORIZONS:
            self.assertEqual(baseline(x,h)["seasonal_naive"],88+h)
    def test_calibration_quantile(self):
        self.assertIsNone(empirical_radius([1]*23))
        self.assertEqual(empirical_radius(list(range(1,25))),23)
        self.assertEqual(empirical_radius(list(range(1,50))),47)
    def test_full_split_and_maturity(self):
        y=load_fixture()["furniture"]
        params,rows=calendar_evaluation(y,12)
        self.assertEqual(len(rows),120*6)
        self.assertTrue(all(r["origin"]>=VALID_END for r in rows))
        # For h=12 the first eligible 24 post-validation errors have matured at target index 35.
        last=[r for r in rows if r["method"]=="last"]
        for r in last[:35]: self.assertIsNone(r["lo"])
        self.assertIsNotNone(last[35]["lo"])
        self.assertTrue(all(r["target"]-r["origin"]==12 for r in last))
        self.assertEqual(score(last)["n_intervals"],85)
    def test_future_value_cannot_change_tuned_first_prediction(self):
        a=load_fixture()["apparel"]
        b=a[:TEST_START]+[int(3*x) for x in a[TEST_START:]]
        p1,r1=calendar_evaluation(a,6);p2,r2=calendar_evaluation(b,6)
        self.assertEqual(p1,p2)
        self.assertEqual([(x["method"],x["yhat"]) for x in r1[:6]],[(x["method"],x["yhat"]) for x in r2[:6]])
    def test_bad_inputs(self):
        with self.assertRaises(ValueError): calendar_evaluation([1]*TEST_END,2)
        with self.assertRaises(ValueError): features([1]*30,5)
if __name__=="__main__":unittest.main()
