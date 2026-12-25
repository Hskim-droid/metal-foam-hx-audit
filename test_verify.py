"""Independent verification & tamper-detection tests for v05 metal foam audit."""
from decimal import Decimal
import json
from pathlib import Path
import unittest

import verify

ROOT = Path(__file__).resolve().parent


class TestVerifyV05(unittest.TestCase):
    def test_table2_middle_row_exceeds_claimed_20_3_pct(self):
        rep = json.loads((ROOT / "report.json").read_text())
        rows = rep["table2_air_vs_water_audit"]["rows"]
        self.assertEqual(len(rows), 3)
        self.assertEqual(Decimal(rows[0]["air_to_water16_pct"]), Decimal("17.6692"))
        self.assertEqual(Decimal(rows[1]["air_to_water16_pct"]), Decimal("21.7425"))
        self.assertTrue(rows[1]["exceeds_text_upper_20_3_pct"])
        self.assertEqual(Decimal(rows[2]["air_to_water16_pct"]), Decimal("20.3263"))

    def test_eq3_separates_foam_from_table2_copper(self):
        rep = json.loads((ROOT / "report.json").read_text())
        mid = rep["eq3_efficiency_crosscheck"]["mid_dT_65.25_to_19.15"]
        # At m_W = 16.36 g/s, foam peak eps=17.8% implies ~561 W (Fig. 5), while Table 2 188 W implies ~5.96% (Fig. 6 copper)
        self.assertGreater(Decimal(mid[0]["implied_Q_at_foam_peak_eps_17_8_W"]), Decimal("545"))
        self.assertLess(Decimal(mid[0]["implied_Q_at_foam_peak_eps_17_8_W"]), Decimal("580"))
        self.assertLess(Decimal(mid[0]["implied_eps_for_table2_pct"]), Decimal("6.2"))

    def test_natural_convection_arithmetic(self):
        rep = json.loads((ROOT / "report.json").read_text())
        nc = rep["natural_convection_arithmetic"]
        # (215 - 16.7)/16.7 = 1187.43%, NOT 1270%
        self.assertEqual(nc["low_flow_16_36"]["exact_increase_pct"], "1187.43")
        # (326 - 34.7)/34.7 = 839.48% (~840%)
        self.assertEqual(nc["high_flow_49_05"]["exact_increase_pct"], "839.48")

    def test_no_pressure_drop_or_blower_power_measured(self):
        rep = json.loads((ROOT / "report.json").read_text())
        gaps = rep["manufacturing_and_blower_gaps"]
        self.assertFalse(gaps["air_pressure_drop_measured"])
        self.assertFalse(gaps["water_pressure_drop_measured"])
        self.assertFalse(gaps["fan_or_pump_power_measured"])
        self.assertFalse(gaps["finned_tube_baseline_present"])
        self.assertTrue(gaps["table2_excluded_from_manufacturing_judgment"])
        self.assertEqual(rep["pdf_text_audit"]["pressure_drop_mentions_pp4_11"], 0)
        self.assertEqual(rep["pdf_text_audit"]["pumping_power_mentions_pp4_11"], 0)

    def test_tamper_detection(self):
        bad_t2 = [list(r) for r in verify.T2_ORACLE]
        bad_t2[1][4] = "260"
        with self.assertRaises(ValueError):
            verify.compute(verify.T1_ORACLE, bad_t2)

        bad_t1 = [list(r) for r in verify.T1_ORACLE]
        bad_t1[0][3] = "27.9"
        with self.assertRaises(ValueError):
            verify.compute(bad_t1, verify.T2_ORACLE)


if __name__ == "__main__":
    unittest.main()
