"""Tests for standard-controlled backend output mapping."""

import json
import unittest

from application.output import StandardOutputMapperFactory
from application.output.standard_3 import (
    _legacy_limit_text,
    _legacy_status_text,
)
from manual_check import build_manual_output


class StandardOutputFactoryTests(unittest.TestCase):
    def test_deferred_standards_return_explicit_empty_skeletons(self):
        for standard in (1, 2, 4, 5, 6, 7, 9):
            with self.subTest(standard=standard):
                output = StandardOutputMapperFactory.create(standard).map()
                self.assertEqual(output.design_standard, standard)
                self.assertEqual(output.status, "NOT_IMPLEMENTED")
                self.assertEqual(output.evaluated_positions, ())
                self.assertIsNone(output.numbered_output)

    def test_standard_eight_is_explicitly_unavailable(self):
        with self.assertRaisesRegex(NotImplementedError, "Haiden Kitei"):
            StandardOutputMapperFactory.create(8)


class Standard3OutputMapperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.output = build_manual_output(3)
        cls.value = cls.output.to_dict()

    def test_output_is_ready_and_json_serializable(self):
        self.assertEqual(self.output.design_standard, 3)
        self.assertEqual(self.output.status, "READY")
        json.dumps(self.value)

    def test_dynamic_collections_follow_manual_input(self):
        self.assertEqual(len(self.output.overhead_wires), 1)
        self.assertEqual(len(self.output.arms), 1)
        self.assertEqual(len(self.output.arms[0]["objects"]), 2)
        self.assertEqual(len(self.output.evaluated_positions), 1)
        self.assertEqual(len(self.output.opening_parts), 3)
        self.assertEqual(
            {item["opening_type"] for item in self.output.opening_parts},
            {"BOX", "R_TYPE", "SMART"},
        )
        self.assertEqual(len(self.output.baseplates), 1)
        self.assertEqual(
            len(self.output.evaluated_positions[0]["load_rows"]),
            4,
        )

    def test_baseplate_output_contains_semantic_and_numbered_results(self):
        baseplate = self.output.baseplates[0]
        self.assertEqual(baseplate["baseplate_type"], "SQUARE_4_RIB_4_BOLT")
        self.assertEqual(baseplate["evaluation_height_m"], 0.0)
        self.assertEqual(baseplate["max_combined_moment_nm"], 13992.1)
        self.assertEqual(baseplate["anchor_bolt"]["total_bolt_count"], 4)
        self.assertEqual(baseplate["anchor_bolt"]["tension_side_bolt_count"], 2)
        self.assertEqual(
            baseplate["anchor_bolt"]["cross_section_area_per_bolt_cm2"],
            4.52,
        )
        self.assertEqual(set(baseplate["numbered_output"]), set(range(1, 39)))
        self.assertEqual(baseplate["numbered_output"][1], 13992.1)
        self.assertEqual(baseplate["numbered_output"][38], "O.K")

    def test_opening_part_report_note_is_created_by_mapper(self):
        opening = next(
            item for item in self.output.opening_parts
            if item["opening_type"] == "BOX"
        )
        self.assertEqual(opening["moment_source"], "LOWEST_EVALUATED_HEIGHT")
        self.assertEqual(opening["critical_section_axis"], "Zy1")
        self.assertEqual(
            opening["engineering_note"],
            "安全側として、地際部の応力を採用し"
            "最弱断面方向にて検討する。(Zy1)",
        )

    def test_smart_opening_output_has_stable_type_and_local_numbering(self):
        opening = next(
            item for item in self.output.opening_parts
            if item["opening_type"] == "SMART"
        )

        self.assertEqual(opening["evaluation_height_m"], 0.45)
        self.assertEqual(opening["pole_diameter_mm"], 171.5)
        self.assertEqual(opening["pole_thickness_mm"], 4.0)
        self.assertEqual(set(opening["numbered_output"]), set(range(1, 12)))
        self.assertEqual(
            opening["numbered_output"][2],
            opening["section_properties"]["outer_distance_y1_mm"],
        )
        self.assertEqual(
            opening["numbered_output"][3],
            opening["section_properties"]["outer_distance_y2_mm"],
        )

    def test_numbered_mapping_contains_every_pdf_slot(self):
        self.assertEqual(set(self.output.numbered_output), set(range(1, 101)))
        expected = {
            1: 60.0,
            2: 1.23,
            3: 2214.0,
            20: 9.03,
            29: 146.7,
            40: 304.8,
            41: 25.5,
            42: 53.3,
            43: 59.1,
            47: 0.028,
            48: "< 1.0",
            49: "・・・O.K",
            53: 89.81,
            66: 1343.4,
            87: 2398.4,
            88: 25.5,
            90: 6382.8,
            91: 13992.1,
            92: 155.8,
            95: 0.663,
            96: "< 1.0",
            97: "・・・O.K",
            98: 1343.4,
            99: 2623.7,
            100: 13992.1,
        }
        for number, value in expected.items():
            with self.subTest(number=number):
                self.assertEqual(self.output.numbered_output[number], value)

    def test_pole_rows_follow_case_three_pdf_mapping(self):
        numbered = self.output.numbered_output

        self.assertEqual(
            tuple(numbered[index] for index in range(54, 58)),
            (146.7, 9.3, 1170.9, 16.5),
        )
        self.assertEqual(
            tuple(numbered[index] for index in range(58, 62)),
            (1, 1, 1, 1),
        )
        self.assertIsNone(numbered[67])
        self.assertIsNone(numbered[71])
        self.assertEqual(numbered[68], 0.058)
        self.assertEqual(numbered[72], 1.0)

    def test_semantic_keys_always_include_units(self):
        position = self.output.evaluated_positions[0]
        self.assertEqual(position["evaluated_position_m"], 0.0)
        self.assertEqual(position["totals"]["combined_moment_nm"], 13992.1)
        self.assertEqual(position["totals"]["bending_stress_n_mm2"], 155.8)

    def test_legacy_comparison_and_status_text_support_ok_and_ng(self):
        self.assertEqual(_legacy_limit_text("OK"), "< 1.0")
        self.assertEqual(_legacy_status_text("OK"), "・・・O.K")
        self.assertEqual(_legacy_limit_text("NG"), "> 1.0")
        self.assertEqual(_legacy_status_text("NG"), "・・・N.G")


if __name__ == "__main__":
    unittest.main()
