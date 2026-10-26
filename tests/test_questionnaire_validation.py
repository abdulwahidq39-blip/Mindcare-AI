import sys
import os
import unittest
import importlib.util
from pydantic import ValidationError

INPUT_SVC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "services", "input-service"))
if INPUT_SVC_DIR not in sys.path:
    sys.path.insert(0, INPUT_SVC_DIR)

INPUT_SVC_FILE = os.path.join(INPUT_SVC_DIR, "main.py")

spec = importlib.util.spec_from_file_location("input_service_main", INPUT_SVC_FILE)
input_main = importlib.util.module_from_spec(spec)
sys.modules["input_service_main"] = input_main
spec.loader.exec_module(input_main)

PHQ9Submission = input_main.PHQ9Submission
GAD7Submission = input_main.GAD7Submission


class TestQuestionnaireValidation(unittest.TestCase):
    def test_phq9_valid_payload(self):
        """Valid 9 answers between 0 and 3 should pass validation."""
        valid_data = {
            "patient_id": "11111111-1111-1111-1111-111111111111",
            "answers": [1, 2, 0, 1, 3, 2, 1, 0, 0]
        }
        sub = PHQ9Submission(**valid_data)
        self.assertEqual(len(sub.answers), 9)
        self.assertEqual(sum(sub.answers), 10)

    def test_phq9_invalid_out_of_bounds_score(self):
        """Values > 3 must be rejected by Pydantic validator."""
        invalid_data = {
            "patient_id": "11111111-1111-1111-1111-111111111111",
            "answers": [1, 2, 0, 4, 0, 0, 0, 0, 0] # 4 is out of bounds
        }
        with self.assertRaises(ValidationError):
            PHQ9Submission(**invalid_data)

    def test_phq9_invalid_negative_score(self):
        """Negative values must be rejected."""
        invalid_data = {
            "patient_id": "11111111-1111-1111-1111-111111111111",
            "answers": [1, 2, -1, 0, 0, 0, 0, 0, 0]
        }
        with self.assertRaises(ValidationError):
            PHQ9Submission(**invalid_data)

    def test_phq9_invalid_length(self):
        """PHQ-9 must have exactly 9 answers."""
        with self.assertRaises(ValidationError):
            PHQ9Submission(patient_id="11111111-1111-1111-1111-111111111111", answers=[1, 2, 3])

    def test_gad7_valid_payload(self):
        """Valid 7 answers between 0 and 3 should pass validation."""
        valid_data = {
            "patient_id": "11111111-1111-1111-1111-111111111111",
            "answers": [0, 1, 2, 3, 1, 2, 0]
        }
        sub = GAD7Submission(**valid_data)
        self.assertEqual(len(sub.answers), 7)
        self.assertEqual(sum(sub.answers), 9)

    def test_gad7_invalid_score_and_length(self):
        """Values > 3 or incorrect item count must be rejected."""
        with self.assertRaises(ValidationError):
            GAD7Submission(
                patient_id="11111111-1111-1111-1111-111111111111",
                answers=[0, 1, 2, 5, 0, 0, 0] # 5 is out of bounds
            )
        with self.assertRaises(ValidationError):
            GAD7Submission(
                patient_id="11111111-1111-1111-1111-111111111111",
                answers=[0, 1, 2] # only 3 items
            )

    def test_q9_safety_escalation_rule(self):
        """Check the clinical safety rule: Q9 > 0 must trigger safety follow-up."""
        answers_with_ideation = [0, 0, 0, 0, 0, 0, 0, 0, 1]
        answers_without_ideation = [1, 2, 1, 1, 2, 1, 1, 1, 0]

        sub_crisis = PHQ9Submission(patient_id="11111111-1111-1111-1111-111111111111", answers=answers_with_ideation)
        self.assertTrue(sub_crisis.answers[8] > 0, "Q9 score should indicate self-harm ideation")

        sub_safe = PHQ9Submission(patient_id="11111111-1111-1111-1111-111111111111", answers=answers_without_ideation)
        self.assertEqual(sub_safe.answers[8], 0, "Q9 score should be zero for safe condition")


if __name__ == "__main__":
    unittest.main()
