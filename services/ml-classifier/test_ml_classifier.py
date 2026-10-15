import unittest
from main import (
    LABEL_MAPPING,
    THERAPY_FRAMEWORK_RECOMMENDATIONS,
    DEFAULT_POLYVAGAL_STATE,
    estimate_severity,
)


class MLClassifierUnitTests(unittest.TestCase):
    def test_seven_classes_configured(self):
        self.assertEqual(len(LABEL_MAPPING), 7)
        self.assertEqual(LABEL_MAPPING[0], "Normal")
        self.assertEqual(LABEL_MAPPING[1], "Depression")
        self.assertEqual(LABEL_MAPPING[2], "Suicidal")
        self.assertEqual(LABEL_MAPPING[3], "Anxiety")
        self.assertEqual(LABEL_MAPPING[4], "Stress")
        self.assertEqual(LABEL_MAPPING[5], "Bipolar")
        self.assertEqual(LABEL_MAPPING[6], "Personality Disorder")

    def test_framework_recommendations_exist_for_all_classes(self):
        for name in LABEL_MAPPING.values():
            self.assertIn(name, THERAPY_FRAMEWORK_RECOMMENDATIONS)

    def test_polyvagal_state_mapping(self):
        self.assertEqual(DEFAULT_POLYVAGAL_STATE["Normal"], "VENTRAL_VAGAL")
        self.assertEqual(DEFAULT_POLYVAGAL_STATE["Depression"], "DORSAL_VAGAL")
        self.assertEqual(DEFAULT_POLYVAGAL_STATE["Anxiety"], "SYMPATHETIC")

    def test_severity_normal(self):
        self.assertEqual(estimate_severity("Normal", 0.95), "NORMAL")

    def test_severity_suicidal_is_critical(self):
        self.assertEqual(estimate_severity("Suicidal", 0.95), "CRITICAL")

    def test_severity_thresholds(self):
        self.assertEqual(estimate_severity("Depression", 0.90), "SEVERE")
        self.assertEqual(estimate_severity("Depression", 0.70), "MODERATE")
        self.assertEqual(estimate_severity("Depression", 0.45), "MILD")

    def test_sentiment_escalation(self):
        # MILD confidence but severe negative sentiment escalates to MODERATE
        self.assertEqual(estimate_severity("Depression", 0.45, sentiment_score=-0.75), "MODERATE")


if __name__ == "__main__":
    unittest.main()

