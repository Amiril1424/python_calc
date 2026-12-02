"""End-to-end checks for the standalone d_st=3 backend simulation."""

import json
import unittest

from standard_3_backend_simulation import (
    build_standard_3_arm_ohw_input,
    generate_standard_3_arm_ohw_report_payload,
    run_standard_3_arm_ohw_simulation,
)


class Standard3BackendSimulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.simulation_input = build_standard_3_arm_ohw_input()
        cls.result = run_standard_3_arm_ohw_simulation(cls.simulation_input)
        cls.payload = cls.result.to_dict()

    def test_input_is_independent_and_matches_arm_ohw_case(self):
        self.assertEqual(self.simulation_input.evaluated_positions_m, (0.0,))
        self.assertEqual(len(self.simulation_input.poles), 2)
        self.assertEqual(len(self.simulation_input.arm_assembly.arm_parts), 1)
        self.assertEqual(len(self.simulation_input.overhead_wires), 1)
        self.assertEqual(
            self.simulation_input.arm_assembly.arm_parts[0]
            .mounted_objects[0].name,
            "AO-11",
        )

    def test_report_payload_contains_each_target_report_group(self):
        self.assertEqual(self.payload["design_standard"], 3)
        self.assertEqual(self.payload["status"], "READY")
        self.assertEqual(len(self.payload["overhead_wires"]), 1)
        self.assertEqual(len(self.payload["arms"]), 1)
        self.assertEqual(len(self.payload["evaluated_positions"]), 1)
        self.assertIsInstance(self.payload["numbered_output"], dict)
        self.assertIn("100", self.payload["numbered_output"])
        self.assertNotIn("101", self.payload["numbered_output"])

    def test_target_calculation_values_are_available_to_report(self):
        position = self.payload["evaluated_positions"][0]
        totals = position["totals"]
        arm = self.payload["arms"][0]

        self.assertEqual(position["evaluated_position_m"], 0.0)
        self.assertEqual(arm["name"], "Arm-1")
        self.assertEqual(arm["objects"][1]["name"], "AO-11")
        self.assertEqual(totals["resultant_horizontal_load_n"], 2623.7)
        self.assertEqual(totals["combined_moment_nm"], 13992.1)
        self.assertEqual(totals["bending_stress_n_mm2"], 155.8)
        self.assertEqual(totals["utilization_ratio"], 0.663)
        self.assertEqual(totals["status_code"], "OK")

    def test_convenience_payload_is_json_serializable(self):
        payload = generate_standard_3_arm_ohw_report_payload()

        serialized = json.dumps(payload, ensure_ascii=False)
        self.assertIn('"design_standard": 3', serialized)


if __name__ == "__main__":
    unittest.main()
