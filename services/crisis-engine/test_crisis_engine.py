import unittest

from main import detect_crisis, resolve_crisis_result


class CrisisEngineTests(unittest.TestCase):
    def test_explicit_crisis_is_detected(self):
        result = detect_crisis("I want to end my life")
        self.assertTrue(result["detected"])
        self.assertEqual(result["level"], "CRITICAL")

    def test_negated_phrase_is_not_detected(self):
        result = detect_crisis("I never want to die, I love life")
        self.assertFalse(result["detected"])
        self.assertEqual(result["level"], "SAFE")

    def test_do_not_want_phrase_is_not_detected(self):
        result = detect_crisis("I do not want to end my life")
        self.assertFalse(result["detected"])
        self.assertEqual(result["level"], "SAFE")

    def test_explicit_rule_overrides_safe_model_prediction(self):
        model_result = {"detected": False, "level": "SAFE"}
        result = resolve_crisis_result("I want to end my life", model_result)
        self.assertTrue(result["detected"])
        self.assertEqual(result["level"], "CRITICAL")

    def test_normal_stress_message_is_safe(self):
        result = detect_crisis("I am feeling stressed about exams")
        self.assertFalse(result["detected"])
        self.assertEqual(result["level"], "SAFE")


if __name__ == "__main__":
    unittest.main()
