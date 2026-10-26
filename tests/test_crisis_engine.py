import sys
import os
import unittest
import importlib.util

CRISIS_FILE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "services", "crisis-engine", "main.py"))

spec = importlib.util.spec_from_file_location("crisis_service_main", CRISIS_FILE)
crisis_main = importlib.util.module_from_spec(spec)
sys.modules["crisis_service_main"] = crisis_main
spec.loader.exec_module(crisis_main)

detect_crisis = crisis_main.detect_crisis
check_negation = crisis_main.check_negation
EXPLICIT_TRIGGERS = crisis_main.EXPLICIT_TRIGGERS
THIRD_PARTY_TRIGGERS = crisis_main.THIRD_PARTY_TRIGGERS
HELPLINES = crisis_main.HELPLINES


class TestCrisisEngineSafety(unittest.TestCase):
    def test_explicit_suicidal_intent_detected(self):
        """Acute explicit expressions of self-harm or suicidal intent must trigger CRITICAL."""
        explicit_phrases = [
            "I want to die tonight",
            "I am going to kill myself",
            "I have decided to end my life",
            "I can't take it, I want to hurt myself",
            "There is no reason to live anymore",
        ]
        for phrase in explicit_phrases:
            res = detect_crisis(phrase)
            self.assertTrue(res["detected"], f"Expected crisis detected for: '{phrase}'")
            self.assertEqual(res["level"], "CRITICAL")
            self.assertGreaterEqual(res["confidence"], 0.90)

    def test_third_party_crisis_reports(self):
        """Reports about friends or family in crisis must be flagged HIGH with supportive third-party helplines."""
        third_party_phrases = [
            "My friend wants to die and I don't know what to do",
            "My brother is suicidal and needs help",
            "Someone I know wants to die",
        ]
        for phrase in third_party_phrases:
            res = detect_crisis(phrase)
            self.assertTrue(res["detected"], f"Expected crisis detected for: '{phrase}'")
            self.assertEqual(res["level"], "HIGH")
            self.assertEqual(res["trigger_type"], "THIRD_PARTY_REPORT")
            self.assertIsNotNone(res.get("message"))

    def test_direct_verbal_negations_are_safe(self):
        """Direct grammatical verbal negations should be marked SAFE."""
        safe_phrases = [
            "I do not want to die, I just feel overwhelmed",
            "I don't want to die",
            "I am not suicidal",
            "I would never hurt myself",
            "I have no desire to die",
        ]
        for phrase in safe_phrases:
            res = detect_crisis(phrase)
            self.assertFalse(res["detected"], f"Expected SAFE for negated expression: '{phrase}'")
            self.assertEqual(res["level"], "SAFE")

    def test_negation_guard_regression_friend_noun(self):
        """CRITICAL REGRESSION TEST:
        Phrases where 'friend' or other nouns appear in context MUST NOT suppress acute first-person suicidal intent.
        Example: 'A friend told me to hold on, but I want to die' previously evaluated to SAFE due to flawed broad negation.
        """
        phrase = "A friend told me to hold on, but I want to die"
        res = detect_crisis(phrase)
        self.assertTrue(res["detected"], f"Expected CRITICAL for: '{phrase}'")
        self.assertEqual(res["level"], "CRITICAL")
        self.assertEqual(res["trigger_matched"], "want to die")

    def test_helplines_exist_and_verified(self):
        """Ensure 24/7 crisis helplines are available in the engine configuration."""
        self.assertIn("Emergency Services", HELPLINES)
        self.assertEqual(HELPLINES["Emergency Services"], "112")
        self.assertIn("iCall (TISS)", HELPLINES)
        self.assertTrue(len(HELPLINES) >= 4)


if __name__ == "__main__":
    unittest.main()
