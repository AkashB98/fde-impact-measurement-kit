import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from impact_kit import adoption, estimators
from impact_kit.gate import decide
from impact_kit.generate import build_scenario, planted_truth
from impact_kit.report import run_scenario


class TestSustainedAdoption(unittest.TestCase):
    def test_exactly_k_of_m_counts(self):
        self.assertEqual(adoption.sustained_series([1, 1, 0, 1])[3], True)

    def test_below_k_does_not_count(self):
        self.assertEqual(adoption.sustained_series([1, 0, 0, 1])[3], False)

    def test_first_m_minus_1_weeks_ineligible(self):
        self.assertEqual(adoption.sustained_series([1, 1, 1, 1])[:3], [None, None, None])

    def test_window_slides(self):
        s = adoption.sustained_series([1, 1, 1, 0, 0, 0, 1])
        self.assertEqual(s[3], True)   # weeks 0-3: 3 active
        self.assertEqual(s[5], False)  # weeks 2-5: 1 active
        self.assertEqual(s[6], False)  # weeks 3-6: 1 active

    def test_all_active_and_none_active(self):
        self.assertTrue(all(v for v in adoption.sustained_series([1] * 8)[3:]))
        self.assertFalse(any(v for v in adoption.sustained_series([0] * 8)[3:]))

    def test_single_good_week_never_counts(self):
        s = adoption.sustained_series([0, 0, 0, 1, 0, 0, 0])
        self.assertFalse(any(v for v in s if v is not None))


class TestGenerator(unittest.TestCase):
    def test_panel_shape_and_cohorts(self):
        accounts = build_scenario("effect")
        self.assertEqual(len(accounts), 48)
        starts = [a["cohort_start"] for a in accounts]
        for s in (7, 12, 17, None):
            self.assertEqual(starts.count(s), 12)
        self.assertTrue(all(len(a["active"]) == 26 for a in accounts))

    def test_deterministic(self):
        self.assertEqual(build_scenario("effect"), build_scenario("effect"))
        self.assertEqual(build_scenario("null"), build_scenario("null"))

    def test_null_truth_is_exactly_zero(self):
        self.assertEqual(planted_truth(build_scenario("null")), 0.0)

    def test_effect_truth_planted(self):
        self.assertGreater(planted_truth(build_scenario("effect")), 0.30)


class TestEstimators(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.eff = run_scenario("effect")
        cls.null = run_scenario("null")

    def test_naive_overstates_effect(self):
        self.assertGreater(self.eff["naive_pre_post"], self.eff["planted_truth"])

    def test_naive_false_positive_on_null(self):
        # No program effect at all, yet naive pre/post "finds" one: the trend.
        self.assertGreater(self.null["naive_pre_post"], 0.05)
        self.assertEqual(self.null["planted_truth"], 0.0)

    def test_pooled_did_biased_under_staggering(self):
        bias = self.eff["pooled_did"] - self.eff["planted_truth"]
        self.assertLess(bias, -0.05)  # attenuated by misclassified exposure
        self.assertLess(self.eff["pooled_did"], self.eff["event_study_did"])

    def test_event_study_recovers_effect(self):
        self.assertLessEqual(
            abs(self.eff["event_study_did"] - self.eff["planted_truth"]), 0.10)

    def test_event_study_near_zero_on_null(self):
        self.assertLessEqual(abs(self.null["event_study_did"]), 0.10)

    def test_event_study_has_all_cohorts(self):
        self.assertEqual(set(self.eff["event_study_per_cohort"]), {"7", "12", "17"})


class TestGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.eff = run_scenario("effect")
        cls.null = run_scenario("null")

    def test_gate_continue_on_effect(self):
        self.assertEqual(self.eff["gate"]["verdict"], "CONTINUE")

    def test_gate_stop_on_null(self):
        self.assertEqual(self.null["gate"]["verdict"], "STOP")

    def test_ci_including_zero_forces_stop(self):
        self.assertEqual(decide(0.30, -0.05, 0.65)["verdict"], "STOP")

    def test_below_floor_forces_stop_even_with_tight_ci(self):
        self.assertEqual(decide(0.05, 0.02, 0.08)["verdict"], "STOP")

    def test_clearing_both_continues(self):
        self.assertEqual(decide(0.30, 0.12, 0.48)["verdict"], "CONTINUE")


if __name__ == "__main__":
    unittest.main()
