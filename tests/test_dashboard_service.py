import sys
import os
import unittest
import importlib.util
from fastapi.testclient import TestClient

DASHBOARD_SVC_FILE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "services", "dashboard-service", "main.py"))

spec = importlib.util.spec_from_file_location("dashboard_service_main", DASHBOARD_SVC_FILE)
dashboard_main = importlib.util.module_from_spec(spec)
sys.modules["dashboard_service_main"] = dashboard_main
spec.loader.exec_module(dashboard_main)

app = dashboard_main.app
PatientDashboardResponse = dashboard_main.PatientDashboardResponse
MoodDataPoint = dashboard_main.MoodDataPoint


class TestDashboardService(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_endpoint(self):
        """Dashboard service health check should return status."""
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("status", data)
        self.assertEqual(data["service"], "dashboard-service")

    def test_patient_empty_state_unseeded_patient(self):
        """Unseeded patient ID must return authentic transparent empty state, not fabricated numbers."""
        dummy_uuid = "00000000-0000-0000-0000-000000000000"
        resp = self.client.get(f"/api/dashboard/patient/{dummy_uuid}/mood-trend?demo_fixture=false")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        self.assertTrue(data["is_empty_state"])
        self.assertFalse(data["is_demo_fixture"])
        self.assertEqual(len(data["weekly_trajectory"]), 0)
        self.assertIsNone(data["current_phq9"])
        self.assertIsNone(data["current_gad7"])
        self.assertEqual(data["phq9_drop"], 0)
        self.assertFalse(data["clinical_improvement_milestone"])
        self.assertIn("No mood check-ins", data["empty_state_notice"])

    def test_patient_demo_fixture_explicit_request(self):
        """When demo_fixture=true is explicitly requested, fixtures are returned and clearly labeled."""
        dummy_uuid = "00000000-0000-0000-0000-000000000000"
        resp = self.client.get(f"/api/dashboard/patient/{dummy_uuid}/mood-trend?demo_fixture=true")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        self.assertFalse(data["is_empty_state"])
        self.assertTrue(data["is_demo_fixture"])
        self.assertEqual(len(data["weekly_trajectory"]), 7)
        self.assertEqual(data["current_phq9"], 12)
        self.assertEqual(data["phq9_baseline"], 18)
        self.assertEqual(data["phq9_drop"], 6)
        self.assertTrue(data["clinical_improvement_milestone"])
        self.assertIn("Displaying seeded development fixture", data["empty_state_notice"])

    def test_patient_dashboard_schema_validation(self):
        """Verify PatientDashboardResponse model serialization."""
        point = MoodDataPoint(
            date="2026-10-26",
            day="Mon",
            sentiment_polarity=0.35,
            polyvagal_state="VENTRAL_VAGAL",
            sleep_hours=7.5,
            stress_level=2
        )
        dashboard = PatientDashboardResponse(
            patient_id="11111111-1111-1111-1111-111111111111",
            weekly_trajectory=[point],
            current_phq9=8,
            current_gad7=6,
            phq9_baseline=14,
            phq9_drop=6,
            clinical_improvement_milestone=True,
            somatic_streak_days=3,
            dominant_polyvagal_state="VENTRAL_VAGAL",
            is_empty_state=False,
            is_demo_fixture=False
        )
        self.assertEqual(dashboard.phq9_drop, 6)
        self.assertTrue(dashboard.clinical_improvement_milestone)
        self.assertEqual(len(dashboard.weekly_trajectory), 1)


if __name__ == "__main__":
    unittest.main()
