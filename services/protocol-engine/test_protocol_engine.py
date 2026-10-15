import unittest
from engine import ProtocolEngine
from protocols import get_cbt_thought_record, get_tipp_skills, get_physiological_sigh


class ProtocolEngineUnitTests(unittest.TestCase):
    def setUp(self):
        self.engine = ProtocolEngine()

    def test_anxiety_sympathetic_intervention(self):
        intervention = self.engine.select_intervention(
            condition="Anxiety",
            severity="SEVERE",
            polyvagal_state="SYMPATHETIC",
            intent="HELP_SEEKING",
            patterns=[],
            symptoms=["racing heart", "panic"]
        )
        self.assertEqual(intervention["intervention_type"], "PHYSIOLOGICAL_SIGH")
        self.assertIn("Polyvagal", intervention["framework"])

    def test_depression_dorsal_intervention(self):
        intervention = self.engine.select_intervention(
            condition="Depression",
            severity="MODERATE",
            polyvagal_state="DORSAL_VAGAL",
            intent="VENTING",
            patterns=[],
            symptoms=["numb", "exhausted"]
        )
        self.assertEqual(intervention["intervention_type"], "DORSAL_REGULATION_ACTIVATION")
        self.assertIn("5-4-3-2-1", intervention["exercise"]["title"])

    def test_reassurance_seeking_pattern_priority(self):
        intervention = self.engine.select_intervention(
            condition="Anxiety",
            severity="MILD",
            polyvagal_state="SYMPATHETIC",
            intent="REASSURANCE_SEEKING",
            patterns=["REASSURANCE_SEEKING"],
            symptoms=[]
        )
        self.assertEqual(intervention["intervention_type"], "REASSURANCE_INTERRUPT")
        self.assertIn("Uncertainty", intervention["exercise"]["title"])

    def test_suicidal_triggers_crisis_safety_plan(self):
        result = self.engine.generate_response(
            patient_message="I want to die tonight",
            condition="Suicidal",
            severity="CRITICAL",
            polyvagal_state="DORSAL_VAGAL",
            intent="CRISIS_SIGNAL",
            patterns=[],
            symptoms=[]
        )
        self.assertTrue(result["is_crisis"])
        self.assertIn("9152987821", result["response_text"])

    def test_protocol_response_structure(self):
        result = self.engine.generate_response(
            patient_message="I have so much work pressure and I can't breathe",
            condition="Stress",
            severity="MODERATE",
            polyvagal_state="SYMPATHETIC",
            intent="VENTING",
            patterns=[],
            symptoms=["chest tight"]
        )
        self.assertFalse(result["is_crisis"])
        self.assertIn("response_text", result)
        self.assertIn("exercise", result)
        self.assertIn("title", result["exercise"])
        self.assertTrue(len(result["response_text"]) > 50)


if __name__ == "__main__":
    unittest.main()

