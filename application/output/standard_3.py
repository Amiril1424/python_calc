"""Confirmed d_st=3 output mapping for the legacy numbered report."""

from dataclasses import asdict
from math import hypot

from calculation.result import Standard34CalculationResult
from calculation.opening_part.standard_3 import (
    BoxTypeOpeningPartResult,
    RTypeOpeningPartResult,
    SmartOpeningPartResult,
)
from calculation.rounding import (
    CalculationValueType,
    DecimalRoundingPolicy,
    rounding_profile_for,
)
from domain.arm import ArmPart
from domain.baseplate import (
    Round4Rib4BoltBaseplate,
    Square4Rib4BoltBaseplate,
    Square8Rib4BoltBaseplate,
    Square8Rib8BoltBaseplate,
)
from domain.standards import DesignStandardCode

from .models import Standard3Output, Standard3OutputSource
from .equations import ArmEquations, PoleEquations


def _status_code(display_status: str) -> str:
    return "OK" if display_status.replace(".", "").upper() == "OK" else "NG"


def _legacy_limit_text(status_code: str) -> str:
    """Return the comparison text printed by the legacy report."""
    return "< 1.0" if status_code == "OK" else "> 1.0"


def _legacy_status_text(status_code: str) -> str:
    """Return the legacy dotted O.K/N.G display text."""
    return "・・・O.K" if status_code == "OK" else "・・・N.G"


class Standard3OutputMapper:
    """Map d_st=3 calculation results without changing engineering values."""

    _STANDARD = DesignStandardCode.OLD_LIGHTING_POLE

    def __init__(self) -> None:
        self.rounding = rounding_profile_for(self._STANDARD)

    def map(self, source: Standard3OutputSource) -> Standard3Output:
        if not isinstance(source, Standard3OutputSource):
            raise TypeError("source must be a Standard3OutputSource")
        if not source.calculation_results:
            raise ValueError("At least one d_st=3 calculation result is required")
        if any(
            result.design_standard.code is not self._STANDARD
            for result in source.calculation_results
        ):
            raise ValueError("Standard3OutputMapper accepts only d_st=3 results")

        first = source.calculation_results[0]
        policy = first.design_standard.wind_pressure_policy
        wind_speed = float(policy.wind_speed_m_s)
        wind_pressure = self.rounding.apply(
            policy.wind_pressure_at(0.0), CalculationValueType.WIND_PRESSURE
        )
        arms = self._arm_outputs(source)
        wires = self._wire_outputs(source, first)
        opening_parts = self._opening_part_outputs(source)
        baseplates = self._baseplate_outputs(source)
        foundation_caissons = self._foundation_caisson_outputs(source)
        pole_equations = PoleEquations(source)
        positions = tuple(
            self._evaluated_position_output(result, pole_equations)
            for result in source.calculation_results
        )
        by_height = {p["evaluated_position_m"]: p for p in positions}
        for opening in opening_parts:
            position = by_height[opening["moment_evaluation_height_m"]]
            opening["equations"] = position["equations"]
        numbered = self._numbered_output(
            source=source,
            first=first,
            wind_speed=wind_speed,
            wind_pressure=wind_pressure,
            wires=wires,
            arms=arms,
            positions=positions,
        )
        return Standard3Output(
            design_standard=3,
            design_standard_name="Old Lighting Pole",
            schema_version="1.0",
            status="READY",
            conditions={
                "standard_label": "JIL",
                "wind_speed_m_s": wind_speed,
                "air_density_kg_m3": float(policy.air_density_kg_m3),
                "wind_pressure_n_m2": wind_pressure,
                "pole_shape_factor": 0.7,
                "arm_object_shape_factor": 1.0,
                "overhead_wire_shape_factor": 1.0,
                "short_term_allowable_bending_stress_n_mm2": (
                    first.direction_results[0]
                    .bending_stress.short_term_allowable_bending_n_mm2
                ),
                "wind_case": {
                    "code": first.direction_results[0].wind_case_name,
                    "direction_deg": first.direction_results[0].wind_direction_deg,
                },
            },
            overhead_wires=wires,
            arms=arms,
            opening_parts=opening_parts,
            baseplates=baseplates,
            evaluated_positions=positions,
            numbered_output=numbered,
            foundation_caissons=foundation_caissons,
        )

    @classmethod
    def _foundation_caisson_outputs(cls, source: Standard3OutputSource):
        """Map all Foundation Caissons without assigning report numbers yet."""

        return tuple(
            cls.map_foundation_caisson_result(item)
            for item in source.foundation_caisson_results
        )

    @staticmethod
    def map_foundation_caisson_result(item):
        """Map one semantic Caisson result into a JSON-ready report block.

        Numbered report slots remain intentionally empty until the annotated
        Caisson PDF mapping is confirmed. Japanese report wording belongs here
        in the output layer, not in the engineering calculation domain.
        """

        calculation = item.calculation
        beta = calculation.beta_solver
        is_safe = (
            calculation.stability_demand
            < calculation.stability_capacity
        )
        if is_safe:
            engineering_note = (
                "h・θ ≦　2.4・L・γ・(Kp/KH)が成立し"
                "この基礎で安全である。"
            )
            comparison_operator = "<"
        else:
            engineering_note = (
                "h・θ >　2.4・L・γ・(Kp/KH)となり"
                "この基礎は再検討が必要である。"
            )
            comparison_operator = ">="

        common_numbered = {
            1: calculation.width_a_mm,
            2: calculation.width_b_mm,
            3: calculation.horizontal_load_n,
            4: calculation.combined_moment_nm,
            5: calculation.depth_mm,
            6: calculation.soil_n_value,
            7: calculation.soil_unit_weight_kn_m3,
            8: calculation.passive_earth_pressure_coefficient,
            9: calculation.internal_friction_angle_deg,
            10: calculation.internal_friction_angle_rad,
            11: calculation.wall_friction_angle_rad,
            12: calculation.passive_pressure_angle_rad,
            13: calculation.foundation_unit_weight_kn_m3,
            14: calculation.ground_reaction_coefficient_factor,
            15: calculation.horizontal_ground_reaction_coefficient_n_cm3,
            16: calculation.horizontal_base_coefficient_n_cm3,
            17: calculation.deformation_modulus_n_cm2,
            18: calculation.horizontal_reference_width_cm,
            19: calculation.vertical_ground_reaction_coefficient_n_cm3,
            20: calculation.vertical_base_coefficient_n_cm3,
            21: calculation.deformation_modulus_n_cm2,
            22: calculation.vertical_reference_width_cm,
        }
        if calculation.calculation_method.value == "TRIANGULAR":
            beta_accuracy_percent = (
                None
                if beta.relative_error is None
                else beta.relative_error * 100.0
            )
            beta_check = (
                "O.K!"
                if beta.converged
                and beta_accuracy_percent is not None
                and beta_accuracy_percent < 0.5
                else "N.O"
            )
            numbered_output = {
                **common_numbered,
                23: calculation.foundation_weight_left_value_kn,
                24: beta.beta_deg,
                25: beta.beta_rad,
                26: calculation.half_width_ratio_n,
                27: calculation.beta_v1,
                28: calculation.beta_v2,
                29: calculation.k1,
                30: calculation.k2,
                31: calculation.k3,
                32: calculation.rotation_angle_rad,
                33: calculation.beta_equation_right_value_kn,
                34: beta_accuracy_percent,
                35: beta_check,
                36: calculation.stability_demand,
                37: calculation.stability_capacity,
                38: engineering_note,
            }
        else:
            numbered_output = {
                **common_numbered,
                23: calculation.k1,
                24: calculation.k2,
                25: calculation.k3,
                26: calculation.rotation_angle_rad,
                27: calculation.stability_demand,
                28: calculation.stability_capacity,
                29: engineering_note,
            }

        return {
            "mapping_status": "NUMBERED_MAPPING_READY",
            "report_profile": (
                f"{calculation.caisson_type.value}_"
                f"{calculation.calculation_method.value}"
            ),
            "name": calculation.name,
            "caisson_type": calculation.caisson_type.value,
            "calculation_method": calculation.calculation_method.value,
            "evaluation_height_m": item.evaluated_position_m,
            "source_wind_case": item.source_wind_case_name,
            "source_wind_direction_deg": item.source_wind_direction_deg,
            "input": {
                "horizontal_load_n": calculation.horizontal_load_n,
                "combined_moment_nm": calculation.combined_moment_nm,
                "width_a_mm": calculation.width_a_mm,
                "width_b_mm": calculation.width_b_mm,
                "depth_mm": calculation.depth_mm,
            },
            "soil_coefficients": {
                "internal_friction_angle_deg": (
                    calculation.internal_friction_angle_deg
                ),
                "passive_earth_pressure_coefficient": (
                    calculation.passive_earth_pressure_coefficient
                ),
                "deformation_modulus_n_cm2": (
                    calculation.deformation_modulus_n_cm2
                ),
                "horizontal_reference_width_cm": (
                    calculation.horizontal_reference_width_cm
                ),
                "vertical_reference_width_cm": (
                    calculation.vertical_reference_width_cm
                ),
                "horizontal_base_coefficient_n_cm3": (
                    calculation.horizontal_base_coefficient_n_cm3
                ),
                "vertical_base_coefficient_n_cm3": (
                    calculation.vertical_base_coefficient_n_cm3
                ),
                "horizontal_ground_reaction_coefficient_n_cm3": (
                    calculation.horizontal_ground_reaction_coefficient_n_cm3
                ),
                "vertical_ground_reaction_coefficient_n_cm3": (
                    calculation.vertical_ground_reaction_coefficient_n_cm3
                ),
            },
            "beta_solver": {
                "beta_rad": beta.beta_rad,
                "beta_deg": beta.beta_deg,
                "residual": beta.residual,
                "relative_error": beta.relative_error,
                "iteration_count": beta.iteration_count,
                "converged": beta.converged,
            },
            "calculation_values": {
                "k1": calculation.k1,
                "k2": calculation.k2,
                "k3": calculation.k3,
                "rotation_angle_rad": calculation.rotation_angle_rad,
                "stability_demand": calculation.stability_demand,
                "stability_capacity": calculation.stability_capacity,
            },
            "safety": {
                "formula": "h・θ < 2.4・L・γ・(Kp/KH)",
                "comparison_operator": comparison_operator,
                "safety_factor": calculation.safety_factor,
                "limit": 1.0,
                "status": calculation.status,
                "engineering_note": engineering_note,
            },
            "numbered_output": numbered_output,
        }

    @classmethod
    def _opening_part_outputs(cls, source: Standard3OutputSource):
        return tuple(
            cls.map_opening_part_result(item)
            for item in source.opening_part_results
        )

    @staticmethod
    def map_opening_part_result(item):
        """Map one Opening Part result into semantic and report outputs."""

        def build_report_output():
            """Keep type-specific report mapping local to one result."""

            report_round = DecimalRoundingPolicy().apply
            calculation = item.calculation
            section = calculation.section_properties
            opening_type = {
                BoxTypeOpeningPartResult: "BOX",
                RTypeOpeningPartResult: "R_TYPE",
                SmartOpeningPartResult: "SMART",
            }.get(type(calculation))
            if opening_type is None:
                raise TypeError(
                    "Unsupported d_st=3 Opening Part calculation result"
                )
            if item.moment_source == "LOWEST_EVALUATED_HEIGHT":
                engineering_note = (
                    "安全側として、地際部の応力を採用し"
                    "最弱断面方向にて検討する。"
                    f"({item.critical_section_axis})"
                )
            elif item.moment_source == "ACTUAL_OPENING_HEIGHT":
                engineering_note = (
                    "開口部下端での応力を採用し"
                    "最弱断面方向にて検討する。"
                    f"({item.critical_section_axis})"
                )
            else:
                raise ValueError(
                    f"Unsupported Opening Part moment source: {item.moment_source}"
                )
            output = {
                "mapping_status": "NUMBERED_MAPPING_READY",
                "name": item.opening_part_name,
                "opening_type": opening_type,
                "report_profile": f"OPENING_PART_{opening_type}",
                "evaluation_height_m": item.evaluation_height_m,
                "moment_source": item.moment_source,
                "moment_evaluation_height_m": item.moment_evaluation_height_m,
                "max_bending_moment_nm": item.max_bending_moment_nm,
                "evaluated_pole_name": item.evaluated_pole_name,
                "material": item.material_name,
                "pole_diameter_mm": item.pole_diameter_mm,
                "pole_thickness_mm": item.pole_thickness_mm,
                "critical_section_axis": item.critical_section_axis,
                "section_modulus_cm3": (
                    section.governing_section_modulus_cm3
                ),
                "bending_stress_n_mm2": calculation.bending_stress_n_mm2,
                "allowable_stress_n_mm2": calculation.allowable_bending_n_mm2,
                "safety_factor": calculation.safety_factor,
                "status": calculation.status,
                "engineering_note": engineering_note,
                "calculation_input": asdict(calculation.calculation_input),
                "geometry": asdict(calculation.geometry),
                "section_properties": asdict(section),
            }
            status_code = _status_code(calculation.status)
            comparison_operator = "<" if status_code == "OK" else ">="
            if isinstance(calculation, BoxTypeOpeningPartResult):
                value = calculation.calculation_input
                geometry = calculation.geometry
                output["numbered_output"] = {
                    1: value.box_width_mm,
                    2: value.opening_width_mm,
                    3: value.box_thickness_mm,
                    4: value.box_dehaba_mm,
                    # c-h retain full precision in calculation. Only their
                    # numbered drawing values are formatted to one decimal.
                    5: report_round(geometry.c_mm, 1),
                    6: report_round(geometry.d_mm, 1),
                    7: report_round(geometry.e_mm, 1),
                    8: value.pole_diameter_mm,
                    9: value.pole_thickness_mm,
                    10: geometry.outer_radius_mm,
                    11: geometry.inner_radius_mm,
                    12: geometry.opening_half_angle_rad,
                    13: geometry.box_edge_half_angle_rad,
                    14: report_round(geometry.h_mm, 1),
                    15: report_round(geometry.f_mm, 1),
                    16: report_round(geometry.g_mm, 1),
                    17: section.combined_ix_cm4,
                    18: section.combined_iy_cm4,
                    19: section.section_modulus_zx_cm3,
                    20: section.section_modulus_zy1_cm3,
                    21: section.section_modulus_zy2_cm3,
                    22: engineering_note,
                    23: section.governing_section_modulus_name,
                    24: value.max_bending_moment_nm,
                    25: section.governing_section_modulus_cm3,
                    26: calculation.bending_stress_n_mm2,
                    27: comparison_operator,
                    28: calculation.allowable_bending_n_mm2,
                    29: _legacy_status_text(status_code),
                }
            elif isinstance(calculation, RTypeOpeningPartResult):
                value = calculation.calculation_input
                geometry = calculation.geometry
                output["numbered_output"] = {
                    1: value.opening_width_mm,
                    2: geometry.outer_radius_mm,
                    3: geometry.inner_radius_mm,
                    4: geometry.opening_half_angle_rad,
                    5: value.pole_diameter_mm,
                    6: value.pole_thickness_mm,
                    7: report_round(geometry.centroid_offset_h_mm, 1),
                    8: report_round(geometry.g_mm, 1),
                    9: section.moment_of_inertia_x_cm4,
                    10: report_round(section.moment_of_inertia_y_cm4, 2),
                    11: section.section_modulus_x_cm3,
                    12: section.section_modulus_y1_cm3,
                    13: section.section_modulus_y2_cm3,
                    14: engineering_note,
                    15: section.governing_section_modulus_name,
                    16: value.max_bending_moment_nm,
                    17: section.governing_section_modulus_cm3,
                    18: calculation.bending_stress_n_mm2,
                    19: comparison_operator,
                    20: calculation.allowable_bending_n_mm2,
                    21: _legacy_status_text(status_code),
                }
            elif isinstance(calculation, SmartOpeningPartResult):
                # Mirrors VBA print_smart(0..10); this numbering is local to
                # the Smart Opening report block, not the main pole report.
                output["numbered_output"] = {
                    1: section.outer_distance_x_mm,
                    2: section.outer_distance_y1_mm,
                    3: section.outer_distance_y2_mm,
                    4: section.moment_of_inertia_x_cm4,
                    5: section.moment_of_inertia_y_cm4,
                    6: section.section_modulus_zx_cm3,
                    7: section.section_modulus_zy1_cm3,
                    8: section.section_modulus_zy2_cm3,
                    9: section.governing_section_modulus_cm3,
                    10: calculation.bending_stress_n_mm2,
                    11: calculation.safety_factor,
                }
            return output

        return build_report_output()

    @classmethod
    def _baseplate_outputs(cls, source: Standard3OutputSource):
        return tuple(
            cls.map_baseplate_result(item)
            for item in source.baseplate_results
        )

    @staticmethod
    def map_baseplate_result(item):
        """Map one semantic Baseplate result, including its report slots."""

        result = item.calculation
        value = result.baseplate_input
        anchor = result.anchor_bolt
        anchor_check = anchor.tensile_check
        plate_check = result.plate_check
        geometry = asdict(result.geometry)
        if isinstance(value, Round4Rib4BoltBaseplate):
            primary_size = value.diameter_mm
            bolt_layout = value.pitch_circle_diameter_mm
            rib_angle = None
            pole_diameter = item.pole_diameter_at_base_mm
        elif isinstance(
            value,
            (Square8Rib4BoltBaseplate, Square8Rib8BoltBaseplate),
        ):
            primary_size = value.width_mm
            bolt_layout = value.bolt_pitch_mm
            rib_angle = value.rib_angle_deg
            pole_diameter = None
        elif isinstance(value, Square4Rib4BoltBaseplate):
            primary_size = value.width_mm
            bolt_layout = value.bolt_pitch_mm
            rib_angle = None
            pole_diameter = None
        else:
            raise TypeError("Unsupported d_st=3 Baseplate result input")

        def geometry_value(name):
            return geometry.get(name)

        numbered = {
            1: result.max_combined_moment_nm,
            2: result.baseplate_type.value,
            3: primary_size,
            4: bolt_layout,
            5: value.plate_thickness_mm,
            6: value.bolt_diameter_mm,
            7: anchor.total_bolt_count,
            8: anchor.tension_side_bolt_count,
            9: value.concrete_strength_n_mm2,
            10: rib_angle,
            11: pole_diameter,
            12: geometry_value("distance_bolt_to_plate_side_mm"),
            13: geometry_value("tension_bolt_to_compression_edge_mm"),
            14: geometry_value("plate_lever_arm_l1_mm")
            or geometry_value("bolt_to_rib_edge_l1_mm"),
            15: geometry_value("bolt_to_center_l2_mm"),
            16: geometry_value("bolt_to_center_dt_mm"),
            17: geometry_value("effective_width_b1_mm")
            or geometry_value("rib_edge_width_b1_mm"),
            18: geometry_value("diagonal_width_b2_mm")
            or geometry_value("rib_to_plate_edge_b2_mm"),
            19: geometry_value("rib_distribution_h_mm"),
            20: geometry_value("rib_distribution_g_mm"),
            21: geometry_value("plate_outer_radius_a_mm"),
            22: anchor.cross_section_area_per_bolt_cm2,
            23: anchor.tension_force_per_bolt_n,
            24: anchor_check.stress_n_mm2,
            25: anchor_check.allowable_stress_n_mm2,
            26: anchor_check.utilization_ratio,
            27: anchor.allowable_adhesion_stress_n_mm2,
            28: anchor.calculated_adhesion_length_mm,
            29: anchor.minimum_20d_length_mm,
            30: anchor.required_minimum_anchor_length_mm,
            31: result.plate_bending_effect_value,
            32: result.plate_bending_effect_unit,
            33: plate_check.stress_n_mm2,
            34: plate_check.allowable_stress_n_mm2,
            35: plate_check.utilization_ratio,
            36: anchor_check.status,
            37: plate_check.status,
            38: result.overall_status,
        }
        return {
            "name": result.baseplate_name,
            "baseplate_type": result.baseplate_type.value,
            "evaluation_height_m": item.evaluated_position_m,
            "source_wind_case": item.source_wind_case_name,
            "source_wind_direction_deg": item.source_wind_direction_deg,
            "evaluated_pole_name": item.evaluated_pole_name,
            "pole_diameter_at_base_mm": item.pole_diameter_at_base_mm,
            "input": {
                "primary_plate_size_mm": primary_size,
                "bolt_pitch_or_pcd_mm": bolt_layout,
                "plate_thickness_mm": value.plate_thickness_mm,
                "bolt_diameter_mm": value.bolt_diameter_mm,
                "concrete_strength_n_mm2": value.concrete_strength_n_mm2,
                "rib_angle_deg": rib_angle,
            },
            "max_combined_moment_nm": result.max_combined_moment_nm,
            "geometry": geometry,
            "anchor_bolt": {
                "total_bolt_count": anchor.total_bolt_count,
                "tension_side_bolt_count": anchor.tension_side_bolt_count,
                "cross_section_area_per_bolt_cm2": (
                    anchor.cross_section_area_per_bolt_cm2
                ),
                "tension_force_per_bolt_n": anchor.tension_force_per_bolt_n,
                "tensile_stress_n_mm2": anchor_check.stress_n_mm2,
                "allowable_tensile_stress_n_mm2": (
                    anchor_check.allowable_stress_n_mm2
                ),
                "utilization_ratio": anchor_check.utilization_ratio,
                "status": anchor_check.status,
                "allowable_adhesion_stress_n_mm2": (
                    anchor.allowable_adhesion_stress_n_mm2
                ),
                "calculated_adhesion_length_mm": (
                    anchor.calculated_adhesion_length_mm
                ),
                "minimum_20d_length_mm": anchor.minimum_20d_length_mm,
                "required_minimum_anchor_length_mm": (
                    anchor.required_minimum_anchor_length_mm
                ),
            },
            "plate": {
                "bending_effect_value": result.plate_bending_effect_value,
                "bending_effect_unit": result.plate_bending_effect_unit,
                "bending_stress_n_mm2": plate_check.stress_n_mm2,
                "allowable_bending_stress_n_mm2": (
                    plate_check.allowable_stress_n_mm2
                ),
                "utilization_ratio": plate_check.utilization_ratio,
                "status": plate_check.status,
            },
            "overall_status": result.overall_status,
            "numbered_output": numbered,
        }

    def _wire_outputs(self, source, first):
        inputs = {wire.name: wire for wire in source.overhead_wires}
        result_by_name = {}
        for calculation in source.calculation_results:
            for result in calculation.overhead_wire_aggregation.wire_results:
                result_by_name.setdefault(result.wire_name, result)
        outputs = []
        for wire in source.overhead_wires:
            result = result_by_name.get(wire.name)
            if result is None:
                continue
            direction = result.directional_results[0]
            fixed_tension = self.rounding.apply(
                wire.tension_from_line_load(result.fix_load_per_length_n_m),
                CalculationValueType.LOAD,
            )
            outputs.append({
                "name": wire.name,
                "diameter_mm": wire.diameter_mm,
                "mass_per_length_kg_m": wire.mass_per_length_kg_m,
                "elevation_m": wire.elevation_m,
                "span_length_m": wire.span_length_m,
                "sag_ratio_percent": wire.sag_ratio_percent,
                "wind_coefficient": result.cf,
                "fix_load_per_length_n_m": result.fix_load_per_length_n_m,
                "fixed_tension_n": fixed_tension,
                "combined_wind_line_load_n_m": direction.combined_wind_line_load_n_m,
                "wind_tension_n": direction.wind_tension_n,
            })
        return tuple(outputs)

    def _arm_outputs(self, source):
        if source.arm_assembly is None:
            return ()
        # The lowest evaluation contains every active arm, in input order.
        # Match by position, not name: two separate arms may share a title.
        lowest = min(source.calculation_results, key=lambda item: item.evaluated_position_m)
        if lowest.arm_aggregation is None:
            return ()
        active_parts = (
            part for part in source.arm_assembly.arm_parts
            if part.arm.installation_height_m >= lowest.evaluated_position_m
        )
        outputs = []
        equations = ArmEquations()
        parts = sorted(
            zip(active_parts, lowest.arm_aggregation.arm_results, strict=True),
            key=lambda pair: pair[0].arm.installation_height_m,
            reverse=True,
        )
        for part, result in parts:
            objects = tuple(
                self._arm_object_output(part, object_result)
                for object_result in result.object_results
            )
            safety = result.wind_combination_safety
            outputs.append({
                "name": part.arm.name,
                "arm_type": part.arm.arm_type.value,
                "material": part.arm.material.name,
                "diameter_mm": part.arm.diameter_mm,
                "thickness_mm": part.arm.thickness_mm,
                "total_length_m": part.arm.total_length_m,
                "exposed_length_m": part.arm.exposed_length_m,
                "installation_height_m": part.arm.installation_height_m,
                "fixed_angle_deg": part.arm.fixed_angle_deg,
                "quantity": 1,
                "specification": {
                    "section_area_cm2": result.specification.section_area_cm2,
                    "section_modulus_cm3": result.specification.section_modulus_cm3,
                    "moment_of_inertia_cm4": result.specification.moment_of_inertia_cm4,
                    "radius_of_gyration_cm": result.specification.radius_of_gyration_cm,
                    "fix_load_n": result.specification.fix_load_n,
                    "projected_area_m2": result.specification.front_projected_area_m2,
                    "wind_coefficient": part.arm.shape_factor,
                },
                "objects": objects,
                "totals": {
                    "fix_load_n": result.total_fix_load_n,
                    "wind_load_n": self.rounding.apply(
                        sum(item["wind_load_n"] for item in objects), CalculationValueType.LOAD
                    ),
                    "moment_due_to_fix_load_nm": result.total_fix_load_moment_at_arm_support_nm,
                    "moment_due_to_wind_load_nm": result.total_wind_moment_at_arm_support_nm,
                    "combined_moment_nm": safety.moment_nm,
                    "bending_stress_n_mm2": safety.bending_stress_n_mm2,
                    "allowable_stress_n_mm2": safety.allowable_stress_n_mm2,
                    "utilization_ratio": safety.utilization_ratio,
                    "limit_ratio": 1.0,
                    "status_code": _status_code(safety.status),
                    "status_display": safety.status,
                },
            })
            outputs[-1]["equations"] = equations.build(outputs[-1], len(outputs))
        return tuple(outputs)

    def _arm_object_output(self, part: ArmPart, result):
        if result.object_index == 0:
            quantity = 1
            coefficient = part.arm.shape_factor
        else:
            mounted = part.mounted_objects[result.object_index - 1]
            quantity = mounted.quantity
            coefficient = mounted.base_wind_coefficient
        direction = result.directional_results[0]
        return {
            "index": result.object_index,
            "name": result.object_name,
            "object_type": str(result.object_type),
            "quantity": quantity,
            "fix_load_n": result.fix_load_n,
            "projected_area_m2": direction.directional_projected_area_m2,
            "wind_coefficient": coefficient,
            "wind_load_n": direction.wind_load_n,
            "horizontal_load_distance_m": result.horizontal_load_distance_m,
            "wind_load_distance_m": result.wind_load_distance_m,
            "unit_fix_load_n": result.fix_load_n / quantity,
            "unit_front_wind_load_n": result.front_wind_load_n / quantity,
            "unit_wind_load_n": direction.wind_load_n / quantity,
            "moment_due_to_fix_load_nm": result.fix_load_moment_at_arm_support_nm,
            "moment_due_to_wind_load_nm": result.wind_moment_at_arm_support_nm,
        }

    def _evaluated_position_output(self, result: Standard34CalculationResult, equations):
        direction = result.direction_results[0]
        load_rows = []
        if result.arm_aggregation is not None:
            for arm in result.arm_aggregation.arm_results:
                inputs = [obj.directional_results[0] for obj in arm.object_results]
                load_rows.append({
                    "source_type": "ARM",
                    "name": arm.arm_name,
                    "quantity": 1,
                    "fix_load_n": arm.total_fix_load_n,
                    "wind_load_n": self.rounding.apply(
                        sum(obj.wind_load_n for obj in inputs), CalculationValueType.LOAD
                    ),
                    "wind_moment_nm": self.rounding.apply(
                        sum(obj.wind_moment_at_pole_x_nm for obj in inputs),
                        CalculationValueType.MOMENT,
                    ),
                    "elevation_m": arm.installation_height_m,
                    "load_center_height_m": arm.object_results[0].load_center_height_m,
                })
        for item in result.direct_object_aggregation.direct_object_results:
            directional = item.directional_results[0]
            load_rows.append({
                "source_type": "DIRECT_OBJECT",
                "elevation_m": item.elevation_m,
                "load_center_height_m": item.load_center_height_m,
                "wind_moment_nm": directional.wind_moment_nm,
                "name": item.object_name,
                "quantity": item.quantity,
                "fix_load_n": item.fix_load_n,
                "projected_area_m2": directional.projected_area_m2,
                "wind_coefficient": item.cf,
                "wind_load_n": directional.wind_load_n,
            })
        for item in result.overhead_wire_aggregation.wire_results:
            directional = item.directional_results[0]
            load_rows.append({
                "source_type": "OVERHEAD_WIRE",
                "elevation_m": item.elevation_m,
                "load_center_height_m": item.load_center_height_m,
                "wind_moment_nm": directional.wind_moment_nm,
                "name": item.wire_name,
                "quantity": 1,
                "fix_load_n": item.fix_load_n,
                "projected_area_m2": directional.directional_projected_area_m2,
                "wind_coefficient": item.cf,
                "wind_load_n": directional.wind_load_n,
            })
        for item in reversed(result.pole_aggregation.pole_results):
            directional = item.directional_results[0]
            load_rows.append({
                "source_type": "POLE",
                "elevation_m": item.geometry.active_top_m,
                "name": item.geometry.pole_name,
                "quantity": 1,
                "fix_load_n": item.fix_load_n,
                "projected_area_m2": item.projected_area_m2,
                "wind_coefficient": item.cf,
                "wind_load_n": item.wind_load_n,
                "load_center_height_m": item.geometry.load_center_height_m,
                "wind_moment_nm": item.wind_moment_nm,
            })
        order = {"DIRECT_OBJECT": 0, "OVERHEAD_WIRE": 1, "ARM": 2, "POLE": 3}
        load_rows.sort(key=lambda row: (order[row["source_type"]], -row["elevation_m"]))
        for row in load_rows:
            row["unit_wind_load_n"] = row["wind_load_n"] / row["quantity"]
            row["unit_fix_load_n"] = row["fix_load_n"] / row["quantity"]
        stress = direction.bending_stress
        return {
            "evaluated_position_m": result.evaluated_position_m,
            "evaluated_pole_name": result.evaluated_pole_name,
            "material": result.material_name,
            "diameter_mm": result.section_properties.diameter_mm,
            "thickness_mm": result.section_properties.thickness_mm,
            "section_modulus_cm3": result.section_properties.section_modulus_cm3,
            "load_rows": tuple(load_rows),
            "equations": equations.build(result, load_rows),
            "totals": {
                "vertical_fix_load_n": result.total_fix_load_n,
                "ordinary_wind_load_n": direction.total_wind_load_n,
                "wire_wind_tension_n": direction.total_wind_tension_n,
                "resultant_horizontal_load_n": direction.resultant_wind_load_n,
                "moment_due_to_arm_fix_load_nm": (
                    0.0 if result.arm_aggregation is None else sum(
                        item.total_fix_load_moment_at_arm_support_nm
                        for item in result.arm_aggregation.arm_results
                    )
                ),
                "ordinary_wind_moment_nm": direction.ordinary_wind_moment_x_nm,
                "wire_tension_moment_nm": abs(direction.wire_tension_moment_y_nm),
                "combined_moment_nm": direction.combined_wind_moment_nm,
                "bending_stress_n_mm2": stress.bending_stress_n_mm2,
                "allowable_stress_n_mm2": stress.short_term_allowable_bending_n_mm2,
                "utilization_ratio": stress.safety_factor,
                "limit_ratio": 1.0,
                "status_code": _status_code(stress.status),
                "status_display": stress.status,
            },
        }

    def _numbered_output(self, *, source, first, wind_speed, wind_pressure,
                         wires, arms, positions):
        numbered = {number: None for number in range(1, 101)}
        allowable = first.direction_results[0].bending_stress.short_term_allowable_bending_n_mm2
        air_density = float(
            first.design_standard.wind_pressure_policy.air_density_kg_m3
        )
        numbered.update({
            1: wind_speed, 2: air_density, 3: wind_pressure,
            4: 0.7, 5: 1.0, 6: 1.0, 7: allowable,
        })
        if wires:
            wire = wires[0]
            numbered.update({
                8: wire["name"], 9: wire["diameter_mm"],
                10: wire["mass_per_length_kg_m"], 11: wire["span_length_m"],
                12: wire["sag_ratio_percent"], 13: wire["span_length_m"],
                14: wire["fixed_tension_n"], 15: wire["wind_tension_n"],
                16: wire["combined_wind_line_load_n_m"],
            })
        if arms:
            arm = arms[0]
            objects = arm["objects"]
            body = objects[0]
            mounted = objects[1] if len(objects) > 1 else None
            total = arm["totals"]
            arm_status = total["status_code"]
            numbered.update({
                17: arm["diameter_mm"], 18: arm["thickness_mm"],
                19: arm["material"], 20: arm["specification"]["section_modulus_cm3"],
                21: body["name"], 22: None if mounted is None else mounted["name"],
                23: body["unit_fix_load_n"], 24: None if mounted is None else mounted["unit_fix_load_n"],
                25: body["quantity"], 26: None if mounted is None else mounted["quantity"],
                27: body["fix_load_n"], 28: None if mounted is None else mounted["fix_load_n"],
                29: total["fix_load_n"], 30: body["projected_area_m2"],
                31: None if mounted is None else mounted["projected_area_m2"],
                32: body["wind_coefficient"], 33: None if mounted is None else mounted["wind_coefficient"],
                34: body["unit_wind_load_n"], 35: None if mounted is None else mounted["unit_wind_load_n"],
                36: body["quantity"], 37: None if mounted is None else mounted["quantity"],
                38: body["wind_load_n"], 39: None if mounted is None else mounted["wind_load_n"],
                40: total["wind_load_n"], 41: total["moment_due_to_fix_load_nm"],
                42: total["moment_due_to_wind_load_nm"], 43: total["combined_moment_nm"],
                44: total["bending_stress_n_mm2"], 45: total["bending_stress_n_mm2"],
                46: total["allowable_stress_n_mm2"], 47: total["utilization_ratio"],
                48: _legacy_limit_text(arm_status),
                49: _legacy_status_text(arm_status),
            })
        position = min(positions, key=lambda item: item["evaluated_position_m"])
        totals = position["totals"]
        numbered.update({
            50: position["diameter_mm"], 51: position["thickness_mm"],
            52: position["material"], 53: position["section_modulus_cm3"],
            66: totals["vertical_fix_load_n"],
            87: totals["ordinary_wind_load_n"],
            88: totals["moment_due_to_arm_fix_load_nm"],
            89: totals["ordinary_wind_moment_nm"],
            90: totals["wire_tension_moment_nm"],
            91: totals["combined_moment_nm"],
            92: totals["bending_stress_n_mm2"],
            93: totals["bending_stress_n_mm2"],
            94: totals["allowable_stress_n_mm2"],
            95: totals["utilization_ratio"],
            96: _legacy_limit_text(totals["status_code"]),
            97: _legacy_status_text(totals["status_code"]),
            98: totals["vertical_fix_load_n"],
            99: totals["resultant_horizontal_load_n"],
            100: totals["combined_moment_nm"],
        })
        # The original Case 3 PDF has fixed slots, independent of the new table.
        legacy_order = {"ARM": 0, "DIRECT_OBJECT": 1, "OVERHEAD_WIRE": 2, "POLE": 3}
        slots = sorted(position["load_rows"], key=lambda row: legacy_order[row["source_type"]])[:4]
        for index, row in enumerate(slots):
            numbered[54 + index] = row["unit_fix_load_n"]
            numbered[58 + index] = row["quantity"]
            numbered[62 + index] = row["fix_load_n"]
            numbered[67 + index] = row.get("projected_area_m2")
            numbered[71 + index] = row.get("wind_coefficient")
            numbered[75 + index] = row["unit_wind_load_n"]
            numbered[79 + index] = row["quantity"]
            numbered[83 + index] = row["wind_load_n"]
        return numbered
