"""Numbered report mapping for d_st=3 Box and R-Type Opening Parts."""

import unittest

from application.output.standard_3 import Standard3OutputMapper
from calculation.opening_part.standard_3 import (
    BoxTypeOpeningPartCalculator,
    BoxTypeOpeningPartInput,
    RTypeOpeningPartCalculator,
    RTypeOpeningPartInput,
)
from calculation.result import Standard3OpeningPartEvaluationResult


def evaluation_result(name, calculation):
    section = calculation.section_properties
    return Standard3OpeningPartEvaluationResult(
        opening_part_name=name,
        evaluation_height_m=0.45,
        moment_source="LOWEST_EVALUATED_HEIGHT",
        moment_evaluation_height_m=0.0,
        max_bending_moment_nm=calculation.calculation_input.max_bending_moment_nm,
        evaluated_pole_name="Pole-1",
        material_name="STK400",
        pole_diameter_mm=calculation.calculation_input.pole_diameter_mm,
        pole_thickness_mm=calculation.calculation_input.pole_thickness_mm,
        critical_section_axis=section.governing_section_modulus_name,
        calculation=calculation,
    )


class OpeningPartOutputMappingTests(unittest.TestCase):
    def test_box_mapping_follows_pdf_numbers_1_through_29(self):
        calculation = BoxTypeOpeningPartCalculator().calculate(
            BoxTypeOpeningPartInput(
                pole_diameter_mm=171.5,
                pole_thickness_mm=4.0,
                box_width_mm=150.0,
                opening_width_mm=130.0,
                box_dehaba_mm=15.0,
                box_thickness_mm=4.5,
                max_bending_moment_nm=13992.1,
                allowable_bending_n_mm2=235.0,
            )
        )
        output = Standard3OutputMapper.map_opening_part_result(
            evaluation_result("Box Type Opening Part", calculation)
        )
        numbered = output["numbered_output"]

        self.assertEqual(output["report_profile"], "OPENING_PART_BOX")
        self.assertEqual(set(numbered), set(range(1, 30)))
        self.assertEqual(numbered[1], 150.0)
        self.assertEqual(numbered[2], 130.0)
        self.assertEqual(numbered[5], 51.9)
        self.assertEqual(numbered[6], 39.6)
        self.assertEqual(numbered[7], 28.2)
        self.assertEqual(numbered[8], 171.5)
        self.assertEqual(numbered[14], 27.6)
        self.assertEqual(numbered[15], 78.8)
        self.assertEqual(numbered[16], 55.8)
        self.assertEqual(numbered[17], 906.12)
        self.assertEqual(numbered[18], 728.07)
        self.assertEqual(numbered[19], 105.67)
        self.assertEqual(numbered[20], 70.59)
        self.assertEqual(numbered[21], 87.3)
        self.assertEqual(numbered[23], "Zy1")
        self.assertEqual(numbered[24], 13992.1)
        self.assertEqual(numbered[25], 70.59)
        self.assertEqual(numbered[26], 198.2)
        self.assertEqual(numbered[27], "<")
        self.assertEqual(numbered[28], 235.0)

    def test_r_type_mapping_follows_pdf_numbers_1_through_21(self):
        calculation = RTypeOpeningPartCalculator().calculate(
            RTypeOpeningPartInput(
                pole_diameter_mm=89.1,
                pole_thickness_mm=4.5,
                opening_width_mm=60.0,
                max_bending_moment_nm=3000.0,
                allowable_bending_n_mm2=235.0,
            )
        )
        output = Standard3OutputMapper.map_opening_part_result(
            evaluation_result("R-Type Opening Part", calculation)
        )
        numbered = output["numbered_output"]

        self.assertEqual(output["report_profile"], "OPENING_PART_R_TYPE")
        self.assertEqual(set(numbered), set(range(1, 22)))
        self.assertEqual(numbered[1], 60.0)
        self.assertEqual(numbered[2], 44.55)
        self.assertEqual(numbered[3], 40.05)
        self.assertEqual(numbered[4], 0.847)
        self.assertEqual(numbered[7], 13.8)
        self.assertEqual(numbered[8], 30.7)
        self.assertEqual(numbered[9], 95.32)
        self.assertEqual(numbered[10], 44.73)
        self.assertEqual(numbered[11], 21.4)
        self.assertEqual(numbered[12], 14.56)
        self.assertEqual(numbered[13], 10.32)
        self.assertEqual(numbered[15], "Zy2")
        self.assertEqual(numbered[16], 3000.0)
        self.assertEqual(numbered[17], 10.32)
        self.assertEqual(numbered[18], 290.7)
        self.assertEqual(numbered[19], ">=")
        self.assertEqual(numbered[20], 235.0)


if __name__ == "__main__":
    unittest.main()
