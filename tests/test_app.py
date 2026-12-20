"""Unit and API tests for the Attendance Margin Calculator."""

from __future__ import annotations

import unittest

from app import create_app
from calculator import calculate_margin, calculate_summary, validate_attendance_payload


class AttendanceMarginCalculatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def test_index_loads(self) -> None:
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Attendance Margin Calculator", res.data)

    def test_static_assets_load(self) -> None:
        for path in ("/static/css/styles.css", "/static/js/app.js"):
            with self.client.get(path) as res:
                self.assertEqual(res.status_code, 200)

    def test_health_endpoint(self) -> None:
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["app"], "Attendance Margin Calculator")

    def test_presets_endpoint(self) -> None:
        res = self.client.get("/api/presets")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertGreaterEqual(len(data["subjects"]), 3)

    def test_exact_can_miss_calculation(self) -> None:
        # 30 / 35 = 85.71%, target 75% -> can skip 5 (30 / 40 = 75.00%)
        result = calculate_margin(attended=30, total=35, target=75)
        self.assertTrue(result["meets_target"])
        self.assertEqual(result["can_miss"], 5)
        self.assertEqual(result["must_attend"], 0)
        self.assertEqual(result["status"], "safe")

    def test_exact_boundary_no_rounding_bug(self) -> None:
        # 3 / 4 = 75.00% exactly
        result = calculate_margin(attended=3, total=4, target=75)
        self.assertTrue(result["meets_target"])
        self.assertEqual(result["can_miss"], 0)
        self.assertEqual(result["must_attend"], 0)
        self.assertEqual(result["status"], "warning")

    def test_exact_must_attend_calculation(self) -> None:
        # 20 / 30 = 66.67%, target 75% -> must attend 10 (30 / 40 = 75.00%)
        result = calculate_margin(attended=20, total=30, target=75)
        self.assertFalse(result["meets_target"])
        self.assertEqual(result["can_miss"], 0)
        self.assertEqual(result["must_attend"], 10)
        self.assertFalse(result["impossible"])

    def test_hundred_percent_unreachable(self) -> None:
        result = calculate_margin(attended=19, total=20, target=100)
        self.assertFalse(result["meets_target"])
        self.assertTrue(result["impossible"])
        self.assertIsNone(result["must_attend"])
        self.assertEqual(result["status"], "critical")

    def test_zero_total_classes(self) -> None:
        result = calculate_margin(attended=0, total=0, target=75)
        self.assertEqual(result["percentage"], 0.0)
        self.assertEqual(result["status"], "neutral")
        self.assertEqual(result["can_miss"], 0)

    def test_validation_rejects_invalid_inputs(self) -> None:
        _, errs = validate_attendance_payload({"attended": 12, "total": 10, "target": 75})
        self.assertIn("attended", errs)

        _, errs = validate_attendance_payload({"attended": -1, "total": 10, "target": 75})
        self.assertIn("attended", errs)

        _, errs = validate_attendance_payload({"attended": 5, "total": 10, "target": 120})
        self.assertIn("target", errs)

        _, errs = validate_attendance_payload({"attended": 5.5, "total": 10, "target": 75})
        self.assertIn("attended", errs)

    def test_calculate_endpoint_success_and_error(self) -> None:
        ok = self.client.post("/api/calculate", json={"subject": "DBMS", "attended": 28, "total": 34, "target": 75})
        self.assertEqual(ok.status_code, 200)
        data = ok.get_json()
        self.assertEqual(data["subject"], "DBMS")
        self.assertEqual(data["can_miss"], 3)

        bad = self.client.post("/api/calculate", json={"attended": 35, "total": 30, "target": 75})
        self.assertEqual(bad.status_code, 400)
        self.assertIn("attended", bad.get_json()["field_errors"])

        invalid_json = self.client.post("/api/calculate", data="nope", content_type="application/json")
        self.assertEqual(invalid_json.status_code, 400)

    def test_summary_endpoint(self) -> None:
        res = self.client.post(
            "/api/summary",
            json={
                "subjects": [
                    {"subject": "DSA", "attended": 34, "total": 40, "target": 75},
                    {"subject": "CN", "attended": 18, "total": 26, "target": 75},
                ]
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["overall"]["attended"], 52)
        self.assertEqual(data["overall"]["total"], 66)
        self.assertEqual(data["overall"]["safe_count"], 1)
        self.assertEqual(data["overall"]["risk_count"], 1)

    def test_summary_validation_error(self) -> None:
        data, errors = calculate_summary("not-a-list")
        self.assertIsNone(data)
        self.assertIn("subjects", errors)

    def test_api_404(self) -> None:
        res = self.client.get("/api/does-not-exist")
        self.assertEqual(res.status_code, 404)


if __name__ == "__main__":
    unittest.main()
