"""Physical invariants, independent optimizers, and fixed-paper regression cases."""
from pathlib import Path
import json
import sys
import unittest

import numpy as np
from scipy.optimize import brentq, lsq_linear

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import simulate as single
import innovation as dual

class OpticalTests(unittest.TestCase):
    def test_passivity_over_one_fsr(self):
        frequency = np.linspace(-single.FSR_GHZ / 2, single.FSR_GHZ / 2, 4001)
        drop, through, _ = single.periodic(frequency)
        self.assertTrue(np.all(drop >= 0) and np.all(through >= 0))
        self.assertLessEqual(float(np.max(drop + through)), 1 + 1e-12)

    def test_periodic_half_power_width(self):
        half_width = brentq(lambda f: single.periodic(f)[0] / single.periodic(0)[0] - .5, .1, 100)
        self.assertAlmostEqual(2 * half_width, 30., places=8)

    def test_equal_bandwidth_cascade(self):
        half_width = brentq(lambda f: (single.periodic(f, dual.BW)[0] / single.periodic(0, dual.BW)[0])**2 - .5, .1, 100)
        self.assertAlmostEqual(2 * half_width, 30., places=8)

    def test_dual_probe_local_observability(self):
        eps = 1e-6
        rng = np.random.default_rng(100)
        jacobian = np.column_stack([
            (dual.observe(np.eye(2)[j]*eps, rng, 0) - dual.observe(-np.eye(2)[j]*eps, rng, 0)) / (2*eps)
            for j in range(2)])
        np.testing.assert_allclose(jacobian, np.eye(2), atol=1e-7)

class AllocationTests(unittest.TestCase):
    def test_feasible_allocation_is_exact(self):
        g = dual.gain_matrix()
        target = g @ np.array([4., 7.])
        np.testing.assert_allclose(dual.box_allocate(g, target), [4., 7.], atol=1e-12)

    def test_boundary_optimum_matches_scipy(self):
        rng = np.random.default_rng(7241)
        for _ in range(60):
            g = dual.gain_matrix(rng.uniform(0, .85), *rng.uniform(.08, .12, 2))
            target = rng.uniform(-1, 4, 2)
            result = dual.box_allocate(g, target)
            reference = lsq_linear(g, target, bounds=(0, 20), tol=1e-12)
            self.assertTrue(np.all((result >= 0) & (result <= 20)))
            self.assertAlmostEqual(float(np.sum((g @ result - target)**2)), 2 * reference.cost, delta=1e-8)

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.t = np.arange(1201) * 1e-5
        self.loss = np.zeros_like(self.t)

    def test_no_excursion_is_zero(self):
        self.assertEqual(single.settling_us({"t": self.t, "loss": self.loss}), 0.)

    def test_recovers_and_stays_below(self):
        self.loss[(self.t >= .006) & (self.t < .0062)] = 2
        self.assertAlmostEqual(single.settling_us({"t": self.t, "loss": self.loss}), 200.)

    def test_never_recovers_is_censored(self):
        self.assertIsNone(single.settling_us({"t": self.t, "loss": np.full_like(self.t, 2.)}))

    def test_last_sample_excursion_is_censored(self):
        indices = np.where((self.t >= .006) & (self.t < .008))[0]
        self.loss[indices[-1]] = 2
        self.assertIsNone(single.settling_us({"t": self.t, "loss": self.loss}))

    def test_empty_observation_window_is_rejected(self):
        with self.assertRaises(ValueError):
            single.settling_us({"t": self.t[:20], "loss": self.loss[:20]})

    def test_nonfinite_loss_is_rejected(self):
        self.loss[650] = np.nan
        with self.assertRaises(ValueError):
            single.settling_us({"t": self.t, "loss": self.loss})

class PaperRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference = json.loads((ROOT / "data/innovation_metrics.json").read_text(encoding="utf-8"))
        g = dual.gain_matrix()
        ghat = dual.calibrate(g)
        cls.runs = {method: dual.run(method, g, ghat) for method in dual.METHODS}

    def test_single_ring_nominal_matches_paper(self):
        reference = json.loads((ROOT / "data/metrics.json").read_text(encoding="utf-8"))
        run = single.simulate()
        self.assertAlmostEqual(float(run["loss"].max()), reference["closed_loop_max_excess_dB"], delta=1e-9)
        self.assertAlmostEqual(single.settling_us(run, .1), reference["step_recovery_to_0p1dB_us"], delta=1e-8)

    def test_all_four_nominal_iae_match_paper(self):
        for method, run in self.runs.items():
            with self.subTest(method=method):
                expected = self.reference["nominal"][method]["differential_IAE_pm_ms"]
                self.assertAlmostEqual(run["metrics"]["differential_IAE_pm_ms"], expected, delta=1e-8)

    def test_power_bounds_and_finite_trajectories(self):
        for run in self.runs.values():
            self.assertTrue(np.all(np.isfinite(run["x"])))
            self.assertTrue(np.all((run["p"] >= 0) & (run["p"] <= 20)))

    def test_unsaturated_matrix_methods_are_equivalent(self):
        np.testing.assert_allclose(self.runs["decoupled"]["x"], self.runs["constrained"]["x"], atol=1e-10)

    def test_unreachable_dual_case_has_censor_flag(self):
        g = dual.gain_matrix(.8)
        run = dual.run("constrained", g, dual.calibrate(g))
        self.assertIsNone(run["metrics"]["recovery_to_0p1dB_us"])
        self.assertTrue(run["metrics"]["recovery_censored_at_2ms"])

if __name__ == "__main__":
    unittest.main()
