"""Report integration: the engine owns the numbers; the mapper owns the symbols."""

from dataclasses import replace
import unittest

from application.output import Standard3OutputSource
from application.output.standard_3 import Standard3OutputMapper
from domain.arm import ArmAssembly, ArmPart
from domain.opening_part import OpeningPartMomentSource, RTypeOpeningPart
from domain.pole import PoleObject
from manual_check import build_d_st_3_input, build_workflow
from tests.regression_scenarios import _direct_objects, _poles


def mapped(scenario):
    workflow = build_workflow(scenario)
    bundle = workflow.calculate_with_opening_parts(scenario.evaluated_positions_m)
    return Standard3OutputMapper().map(Standard3OutputSource(
        calculation_results=bundle.evaluated_position_results,
        poles=scenario.poles,
        direct_objects=scenario.direct_objects,
        overhead_wires=scenario.overhead_wires,
        arm_assembly=scenario.arm_assembly,
        opening_part_results=bundle.opening_part_results,
    ))


class Standard3EquationTests(unittest.TestCase):
    def setUp(self):
        self.case = build_d_st_3_input()

    def test_five_segment_report_all_boundaries(self):
        # WS74228: the two identical arms are separate rows, not a 2·P term.
        poles = tuple(
            PoleObject(
                name=f"Pole-{i}", pole_type="Straight",
                diameter_lower_mm=diameter, diameter_upper_mm=diameter,
                thickness_lower_mm=thickness, thickness_upper_mm=thickness,
                material="STK400", top_elevation_m=top,
            )
            for i, (top, diameter, thickness) in enumerate((
                (6.95, 89.1, 3.2), (6.25, 76.3, 3.2), (4.33, 76.3, 3.2),
                (2.7, 89.1, 3.2), (1.3, 165.2, 4.5),
            ), 1)
        )
        part = self.case.arm_assembly.arm_parts[0]
        arm = replace(part.arm, installation_height_m=6.7, total_length_m=0.15,
                      exposed_length_m=0.15)
        lamp = replace(part.mounted_objects[0], front_area_m2=0.032,
                       side_area_m2=0.032, horizontal_load_distance_m=0.284,
                       base_wind_coefficient=1.2)
        wire = self.case.overhead_wires[0]
        wire.elevation_m = 6.9
        wire.span_length_m = 18
        output = mapped(replace(
            self.case, poles=poles, structure_height_m=6.95,
            evaluated_positions_m=(6.25, 4.33, 2.7, 1.3, 0.0),
            arm_assembly=ArmAssembly((ArmPart(arm, (lamp,)), ArmPart(arm, (lamp,)))),
            overhead_wires=(wire,), opening_parts=(),
        ))
        for i, pos in enumerate(output.evaluated_positions, 1):
            eq = pos["equations"]["wind"]
            self.assertEqual(len(eq["terms"]), i + 3)
            self.assertEqual(eq["terms"][1]["lever"], eq["terms"][2]["lever"])
            self.assertEqual(eq["terms"][-1]["lever"], f"H{i+1}/2")
            self.assertEqual(eq["moment_nm"], pos["totals"]["ordinary_wind_moment_nm"])
        self.assertEqual(output.evaluated_positions[0]["equations"]["wind"]["terms"][0]["lever"],
                         "(H7 − H3 − H4 − H5 − H6)")
        self.assertEqual(output.evaluated_positions[-1]["equations"]["wind"]["terms"][1]["lever"], "H8")

    def test_single_taper_opening_has_its_own_center(self):
        pole = PoleObject(
            name="Taper", pole_type="Taper", diameter_lower_mm=175,
            diameter_upper_mm=75, thickness_lower_mm=4, thickness_upper_mm=4,
            material="STK400", top_elevation_m=10,
        )
        opening = RTypeOpeningPart(
            name="R", evaluation_height_m=0.45, opening_width_mm=60,
            moment_source=OpeningPartMomentSource.ACTUAL_OPENING_HEIGHT,
        )
        output = mapped(replace(
            self.case, poles=(pole,), structure_height_m=10, arm_assembly=None,
            overhead_wires=(), opening_parts=(opening,),
        ))
        base = output.evaluated_positions[0]["equations"]
        cut = output.opening_parts[0]["equations"]
        self.assertEqual(base["wind"]["text"], "Mp1 = P1·H1′")
        self.assertEqual(base["dimensions_m"]["H1′"], 4.333)
        self.assertEqual(cut["wind"]["text"], "Mp1′ = P1·H2′")
        self.assertEqual(cut["dimensions_m"]["H2′"], 4.156)
        self.assertEqual(cut["wind"]["moment_nm"], 7549.0)

    def test_three_segments_and_opening_sources(self):
        openings = tuple(
            RTypeOpeningPart(
                name=source.value, evaluation_height_m=height, opening_width_mm=60,
                moment_source=source,
            )
            for source, height in (
                (OpeningPartMomentSource.LOWEST_EVALUATED_HEIGHT, 3.0),
                (OpeningPartMomentSource.ACTUAL_OPENING_HEIGHT, 3.0),
                (OpeningPartMomentSource.ACTUAL_OPENING_HEIGHT, 0.45),
            )
        )
        output = mapped(replace(
            self.case, poles=_poles(), structure_height_m=8.15, arm_assembly=None,
            overhead_wires=(), opening_parts=openings, evaluated_positions_m=(6.65, 1.65, 0.0),
        ))
        upper, middle, base = output.evaluated_positions[:3]
        self.assertEqual(upper["equations"]["wind"]["text"], "Mp1 = P1·H2/2")
        self.assertEqual(middle["equations"]["wind"]["text"], "Mp2 = P1·(H2/2 + H3) + P2·H3′")
        self.assertEqual(base["equations"]["wind"]["text"],
                         "Mp3 = P1·(H2/2 + H3 + H4) + P2·(H3′ + H4) + P3·H4/2")
        low, taper, straight = (item["equations"] for item in output.opening_parts)
        self.assertEqual(low, base["equations"])
        self.assertEqual(taper["wind"]["terms"][1]["lever"], "(H3′ + H4 − H5)")
        dims = taper["dimensions_m"]
        self.assertAlmostEqual(dims["H3′"] + dims["H4"] - dims["H5"],
                               taper["wind"]["terms"][1]["lever_m"])
        self.assertEqual(straight["wind"]["terms"][-1]["lever"], "(H4 − H6)/2")

    def test_arm_order_quantity_and_exposure(self):
        part = self.case.arm_assembly.arm_parts[0]
        lamp = replace(part.mounted_objects[0], quantity=2)
        upper = ArmPart(replace(
            part.arm, total_length_m=1.0, exposed_length_m=0.8,
        ), (lamp,))
        lower = ArmPart(replace(part.arm, installation_height_m=5.0))
        do = _direct_objects()[0]
        do.quantity = 3
        output = mapped(replace(
            self.case, arm_assembly=ArmAssembly((lower, upper)), direct_objects=(do,),
        ))
        first, second = output.arms
        self.assertEqual(first["equations"]["fix_load"]["text"], "Mw1 = W1·L1/2 + 2·W2·L2")
        self.assertEqual(first["equations"]["wind"]["text"], "Mp1 = P1·L1′/2 + 2·P2·L2")
        self.assertEqual(second["equations"]["wind"]["text"], "Mp2 = P1·L3/2")
        self.assertEqual(first["objects"][0]["wind_load_distance_m"], 0.4)
        self.assertEqual(first["objects"][0]["horizontal_load_distance_m"], 0.5)
        rows = output.evaluated_positions[0]["load_rows"]
        self.assertEqual([r["source_type"] for r in rows],
                         ["DIRECT_OBJECT", "OVERHEAD_WIRE", "ARM", "ARM", "POLE", "POLE"])
        self.assertEqual(rows[2]["wind_load_n"], first["totals"]["wind_load_n"])
        self.assertEqual(rows[3]["wind_load_n"], second["totals"]["wind_load_n"])
        self.assertNotEqual(rows[2]["wind_load_n"], rows[3]["wind_load_n"])
        wind = output.evaluated_positions[0]["equations"]["wind"]
        self.assertEqual(wind["terms"][0]["text"], "3·P1·H4")
        self.assertEqual(wind["terms"][2]["lever"], "H1")
        self.assertEqual(wind["terms"][3]["lever"], "H6")
        self.assertEqual(first["objects"][0]["moment_due_to_wind_load_nm"],
                         round(first["objects"][0]["wind_load_n"] * 0.4, 1))
        self.assertEqual(first["objects"][0]["moment_due_to_fix_load_nm"],
                         round(first["objects"][0]["fix_load_n"] * 0.5, 1))
        self.assertAlmostEqual(wind["terms"][0]["unit_load_n"] * 3, rows[0]["wind_load_n"])
        self.assertAlmostEqual(sum(t["moment_nm"] for t in wind["terms"]), wind["moment_nm"])
