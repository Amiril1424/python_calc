"""Manual runner for validating each design standard against VBA.

Run from the ``python_calc`` directory::

    python manual_check.py
    python manual_check.py --d-st 3 --output report-json
    python manual_check.py --d-st 3 --output numbered-output
    python manual_check.py --d-st 3 --output opening-parts
    python manual_check.py --d-st 3 --output foundation-caisson

Set ``SELECTED_D_ST`` to 1, 2, 3, 4, 5, 6, 7, or 9, then edit only the
matching ``build_d_st_*_input`` function. Only d_st 3 currently contains the
previous example. Other standards intentionally stop until VBA input is added,
so placeholder values cannot be mistaken for approved engineering input.

For d_st 3, ``report-json`` prints the semantic backend payload plus the Case 3
PDF adapter. ``numbered-output`` prints only report slots 1 through 100.
``opening-parts`` prints the Box, R-Type, and Smart Opening semantic results
with their local numbered mappings. ``foundation-caisson`` prints the supplied
Round/Square Caisson input check and size recommendation.
"""

from dataclasses import asdict, dataclass
import argparse
import json
from pprint import pprint

from application.calculation_service import CalculationService
from application.output import Standard3OutputSource, StandardOutputMapperFactory
from application.output.standard_3 import Standard3OutputMapper
from calculation.baseplate.standard_3 import Standard3BaseplateCalculationInput
from calculation.pole_assembly import PoleAssembly
from calculation.standard_126_workflow import Standard126CalculationWorkflow
from calculation.standard_34_workflow import Standard34CalculationWorkflow
from calculation.standard_arm_workflows import (
    Standard5CalculationWorkflow,
    Standard7CalculationWorkflow,
    Standard9CalculationWorkflow,
)
from domain.arm import Arm, ArmAssembly, ArmLoadObject, ArmPart
from domain.baseplate import (
    ImplementedStandard3Baseplate,
    Round4Rib4BoltBaseplate,
    Square4Rib4BoltBaseplate,
    Square8Rib4BoltBaseplate,
    Square8Rib8BoltBaseplate,
)
from domain.conditions import SeismicCondition
from domain.direct_object import DirectObject
from domain.loads import OverdesignFactor
from domain.opening_part import (
    BoxTypeOpeningPart,
    OpeningPartMomentSource,
    RTypeOpeningPart,
    SmartOpeningPart,
)
from calculation.opening_part.standard_3 import SmartOpeningPartInput
from domain.overhead_wire import OverheadWire
from domain.pole import PoleObject
from domain.standards import DesignStandardFactory
from calculation.result import Standard3BaseplateEvaluationResult
from calculation.result import Standard3FoundationCaissonEvaluationResult
from domain.foundation_caisson import (
    FoundationCaissonInput,
    FoundationCaissonType,
)


# Change only this value to select the manual-check standard.
SELECTED_D_ST = 3


class ManualInputNotConfiguredError(RuntimeError):
    """Raised when a VBA comparison case has not been entered yet."""


@dataclass(frozen=True)
class ManualScenario:
    """Input required to construct one standard calculation workflow."""

    design_standard: int
    title: str
    evaluated_positions_m: tuple[float, ...]
    structure_height_m: float | None
    poles: tuple[PoleObject, ...]
    direct_objects: tuple[DirectObject, ...] = ()
    overhead_wires: tuple[OverheadWire, ...] = ()
    arm_assembly: ArmAssembly | None = None
    opening_parts: tuple[
        BoxTypeOpeningPart | RTypeOpeningPart | SmartOpeningPart, ...
    ] = ()
    baseplates: tuple[ImplementedStandard3Baseplate, ...] = ()
    base_elevation_m: float = 0.0
    pole_overdesign_factor: float = 1.0

    # Wind-pressure input. Supply only values required by the standard.
    area_density_code: int | None = None
    basic_wind_speed_m_s: float | None = None

    # Seismic input.
    k_value: float | None = None
    eqa_m_s2: float = 4.71
    eqr: float = 1.0
    enable_optional_seismic: bool = False

    # Wind-case option for d_st 3 and 4.
    include_oblique_wind: bool = False


def _not_configured(design_standard: int) -> ManualScenario:
    raise ManualInputNotConfiguredError(
        f"Input manual untuk d_st = {design_standard} belum dikonfigurasi. "
        f"Isi fungsi build_d_st_{design_standard}_input() menggunakan data VBA."
    )


def _build_act_standard_input(
    *,
    design_standard: int,
    title: str,
) -> ManualScenario:
    """Shared VBA case supplied for d_st 1 and d_st 6."""
    poles = (
        PoleObject(
            name="Pole-1",
            pole_type="Straight",
            diameter_lower_mm=165.2,
            diameter_upper_mm=165.2,
            thickness_lower_mm=4.5,
            thickness_upper_mm=4.5,
            material="STK400",
            top_elevation_m=14.84,
        ),
        PoleObject(
            name="Pole-2",
            pole_type="Straight",
            diameter_lower_mm=190.7,
            diameter_upper_mm=190.7,
            thickness_lower_mm=5.5,
            thickness_upper_mm=5.5,
            material="STK540",
            top_elevation_m=9.69,
        ),
        PoleObject(
            name="Pole-3",
            pole_type="Straight",
            diameter_lower_mm=216.3,
            diameter_upper_mm=216.3,
            thickness_lower_mm=7.0,
            thickness_upper_mm=7.0,
            material="STK540",
            top_elevation_m=4.0,
        ),
    )
    direct_objects = (
        DirectObject(
            name="Lightning Rod",
            object_type="Omni",
            front_area_m2=0.1,
            side_area_m2=0.1,
            mass_per_unit_kg=10,
            elevation_m=16,
            base_wind_coefficient=0.7,
            quantity=1,
            fixed_angle_deg=0,
        ),
        DirectObject(
            name="3-yagi antenna",
            object_type="Omni",
            front_area_m2=0.3,
            side_area_m2=0.3,
            mass_per_unit_kg=11,
            elevation_m=10,
            base_wind_coefficient=1.2,
            quantity=1,
            fixed_angle_deg=0,
        ),
        DirectObject(
            name="Mounting Bracket yagi",
            object_type="Omni",
            front_area_m2=0.11,
            side_area_m2=0.11,
            mass_per_unit_kg=10,
            elevation_m=10,
            base_wind_coefficient=1.2,
            quantity=1,
            fixed_angle_deg=0,
        ),
    )
    overhead_wires = (
        OverheadWire(
            name="DV3.2-2C",
            mass_per_length_kg_m=0.19,
            diameter_mm=11.5,
            elevation_m=7,
            span_length_m=10,
            sag_ratio_percent=3,
            base_wind_coefficient=1.0,
            fixed_angle_deg=0,
            vertical_angle_deg=0,
        ),
    )
    return ManualScenario(
        design_standard=design_standard,
        title=title,
        evaluated_positions_m=(9.69, 4.0, 0.0),
        # d_st 1, 2, and 6 derive this automatically from the highest Pole.
        structure_height_m=None,
        poles=poles,
        direct_objects=direct_objects,
        overhead_wires=overhead_wires,
        area_density_code=2,
        basic_wind_speed_m_s=34,
        k_value=0.5,
        pole_overdesign_factor=1.0,
    )


# =============================================================================
# INPUT d_st = 1 — Act Disaster Prevention
# Pole + Direct Object + OHW; no Arm.
# Required condition: structure height, Area Density Code, and k_value.
# =============================================================================
def build_d_st_1_input() -> ManualScenario:
    return _build_act_standard_input(
        design_standard=1,
        title="Act Disaster Prevention - VBA comparison case",
    )


# =============================================================================
# INPUT d_st = 2 — Fixed Wind Disaster Prevention
# Pole + Direct Object + OHW; no Arm.
# Required: structure height and k_value. Wind speed may be supplied; otherwise
# the standard default is used.
# =============================================================================
def build_d_st_2_input() -> ManualScenario:
    # TODO: Replace this guard with ManualScenario(...) after VBA input arrives.
    return _not_configured(2)


# =============================================================================
# INPUT d_st = 3 — Old Lighting Pole
# Pole + Direct Object + OHW + optional Arm.
# No seismic by default. Straight 90°, optionally oblique 45°.
# Case 3 reference: Pole + Arm + Arm Object + OHW.
# =============================================================================
def build_d_st_3_input() -> ManualScenario:
    # PoleObject.top_elevation_m is cumulative. Pole-2 is the 0.1 m lower
    # straight segment; Pole-1 is the 10.0 m taper segment above it.
    poles = (
        PoleObject(
            name="Pole-2",
            pole_type="Straight",
            diameter_lower_mm=175,
            diameter_upper_mm=175,
            thickness_lower_mm=4,
            thickness_upper_mm=4,
            material="STK400",
            top_elevation_m=0.1,
        ),
        PoleObject(
            name="Pole-1",
            pole_type="Taper",
            diameter_lower_mm=175,
            diameter_upper_mm=75,
            thickness_lower_mm=4,
            thickness_upper_mm=4,
            material="STK400",
            top_elevation_m=10.1,
        ),
    )
    overhead_wires = (
        OverheadWire(
            name="OHW-1",
            mass_per_length_kg_m=0.19,
            diameter_mm=11.5,
            elevation_m=6,
            span_length_m=10,
            sag_ratio_percent=3,
            base_wind_coefficient=1.0,
            fixed_angle_deg=0,
            vertical_angle_deg=0,
        ),
    )

    # Arm Object has no independent Fix Angle. It inherits its Arm Fix Angle.
    arm_assembly = ArmAssembly(
        arm_parts=(
            ArmPart(
                arm=Arm(
                    name="Arm-1",
                    arm_type="SingleRoundStraight",
                    material="STK400",
                    diameter_mm=60.5,
                    thickness_mm=3.8,
                    total_length_m=0.18,
                    exposed_length_m=0.18,
                    installation_height_m=10.1,
                    fixed_angle_deg=0,
                ),
                mounted_objects=(
                    ArmLoadObject(
                        name="AO-11",
                        object_type="Omni",
                        front_area_m2=0.13,
                        side_area_m2=0.13,
                        mass_per_unit_kg=14,
                        horizontal_load_distance_m=0.18,
                        base_wind_coefficient=1.0,
                        quantity=1,
                    ),
                ),
            ),
        )
    )
    opening_parts = (
        BoxTypeOpeningPart(
            name="Box Type Opening Part",
            # Manual input is 450 mm; the calculation engine uses metres.
            evaluation_height_m=0.45,
            box_width_mm=150,
            opening_width_mm=130,
            box_dehaba_mm=15,
            box_thickness_mm=4.5,
            moment_source=OpeningPartMomentSource.LOWEST_EVALUATED_HEIGHT,
        ),
        RTypeOpeningPart(
            name="R-Type Opening Part",
            evaluation_height_m=0.45,
            opening_width_mm=60,
            moment_source=OpeningPartMomentSource.LOWEST_EVALUATED_HEIGHT,
        ),
        SmartOpeningPart(
            name="Smart Opening Type",
            evaluation_height_m=0.45,
            opening_width_mm=130,
            flat_bar_thickness_mm=6,
            flat_bar_length_mm=60,
            flat_bar_distance_mm=155,
            moment_source=OpeningPartMomentSource.LOWEST_EVALUATED_HEIGHT,
        ),
    )
    baseplates = (
        Square4Rib4BoltBaseplate(
            name="Square Baseplate 4 Rib 4 Bolt",
            width_mm=350,
            bolt_pitch_mm=250,
            plate_thickness_mm=25,
            bolt_diameter_mm=24,
            concrete_strength_n_mm2=18,
        ),
    )
    return ManualScenario(
        design_standard=3,
        title="Old Lighting Pole - Case 3 Pole + Arm + AO + OHW",
        evaluated_positions_m=(0.0,),
        structure_height_m=10.1,
        poles=poles,
        overhead_wires=overhead_wires,
        arm_assembly=arm_assembly,
        opening_parts=opening_parts,
        baseplates=baseplates,
        pole_overdesign_factor=1.0,
        include_oblique_wind=False,
    )


# =============================================================================
# INPUT d_st = 4 — Small Sign Board
# Pole + Direct Object + OHW; no Arm.
# No seismic by default. Straight 90°, optionally oblique 45°.
# =============================================================================
def build_d_st_4_input() -> ManualScenario:
    # TODO: Replace this guard with ManualScenario(...) after VBA input arrives.
    return _not_configured(4)


# =============================================================================
# INPUT d_st = 5 — Large Sign Board
# Pole + Direct Object + OHW + required ArmAssembly.
# Straight 90° and oblique 45°; no seismic by default.
# =============================================================================
def build_d_st_5_input() -> ManualScenario:
    # TODO: Replace this guard with ManualScenario(...) after VBA input arrives.
    return _not_configured(5)


# =============================================================================
# INPUT d_st = 6 — Act Tower
# Pole + Direct Object + OHW; no Arm.
# Required condition: structure height, Area Density Code, and k_value.
# =============================================================================
def build_d_st_6_input() -> ManualScenario:
    return _build_act_standard_input(
        design_standard=6,
        title="Act Tower - VBA comparison case",
    )


# =============================================================================
# INPUT d_st = 7 — New JIL
# Pole + Direct Object + OHW + required ArmAssembly; eight wind directions.
# Seismic uses mass × EQa × EQr and significant-figure rounding.
# =============================================================================
def build_d_st_7_input() -> ManualScenario:
    poles = (
        PoleObject(
            name="Pole-3",
            pole_type="Straight",
            diameter_lower_mm=175,
            diameter_upper_mm=175,
            thickness_lower_mm=4,
            thickness_upper_mm=4,
            material="STK400",
            top_elevation_m=1.6,
        ),
        PoleObject(
            name="Pole-2",
            pole_type="Taper",
            diameter_lower_mm=175,
            diameter_upper_mm=75,
            thickness_lower_mm=4,
            thickness_upper_mm=4,
            material="STK400",
            top_elevation_m=7.6,
        ),
        PoleObject(
            name="Pole-1",
            pole_type="Straight",
            diameter_lower_mm=75,
            diameter_upper_mm=75,
            thickness_lower_mm=4,
            thickness_upper_mm=4,
            material="STK400",
            top_elevation_m=10.1,
        ),
    )
    overhead_wires = (
        OverheadWire(
            name="OHW-1 DV3.2-2C",
            mass_per_length_kg_m=0.19,
            diameter_mm=11.5,
            elevation_m=5.75,
            span_length_m=15,
            sag_ratio_percent=3,
            base_wind_coefficient=1.0,
            fixed_angle_deg=180,
            vertical_angle_deg=0,
        ),
    )
    arm_assembly = ArmAssembly(
        arm_parts=(
            ArmPart(
                arm=Arm(
                    name="Arm-1",
                    arm_type="SingleRoundStraight",
                    material="STK400",
                    diameter_mm=60.5,
                    thickness_mm=3.8,
                    total_length_m=0.18,
                    exposed_length_m=0.18,
                    installation_height_m=10.0,
                    fixed_angle_deg=0,
                ),
                mounted_objects=(
                    ArmLoadObject(
                        name="AO-1",
                        object_type="Directional",
                        front_area_m2=0.1,
                        side_area_m2=0.1,
                        mass_per_unit_kg=14,
                        horizontal_load_distance_m=0.18,
                        base_wind_coefficient=1.0,
                        quantity=1,
                    ),
                ),
            ),
        )
    )
    return ManualScenario(
        design_standard=7,
        title="New JIL - Pole + Arm + AO + OHW",
        evaluated_positions_m=(7.6, 0.0),
        structure_height_m=10.1,
        poles=poles,
        overhead_wires=overhead_wires,
        arm_assembly=arm_assembly,
        pole_overdesign_factor=1.0,
        eqa_m_s2=4.71,
        eqr=1.0,
    )


# =============================================================================
# INPUT d_st = 9 — Old Traffic Signal
# Pole + Direct Object + OHW + required ArmAssembly; eight wind directions.
# Decimal rounding and no seismic by default.
# =============================================================================
def build_d_st_9_input() -> ManualScenario:
    # TODO: Replace this guard with ManualScenario(...) after VBA input arrives.
    return _not_configured(9)


SCENARIO_BUILDERS = {
    1: build_d_st_1_input,
    2: build_d_st_2_input,
    3: build_d_st_3_input,
    4: build_d_st_4_input,
    5: build_d_st_5_input,
    6: build_d_st_6_input,
    7: build_d_st_7_input,
    9: build_d_st_9_input,
}


def build_workflow(scenario: ManualScenario):
    """Create the correct workflow for the selected standard."""
    if scenario.design_standard in {1, 2, 6}:
        if not scenario.poles:
            raise ValueError(
                "Pole wajib tersedia untuk menentukan structure_height_m"
            )
        structure_height_m = max(
            pole.top_elevation_m for pole in scenario.poles
        )
    else:
        if scenario.structure_height_m is None:
            raise ValueError(
                f"structure_height_m wajib diisi untuk d_st = "
                f"{scenario.design_standard}"
            )
        structure_height_m = scenario.structure_height_m

    standard = DesignStandardFactory.create(
        design_standard=scenario.design_standard,
        structure_height_m=structure_height_m,
        area_density_code=scenario.area_density_code,
        basic_wind_speed_m_s=scenario.basic_wind_speed_m_s,
        k_value=scenario.k_value,
        eqa_m_s2=scenario.eqa_m_s2,
        eqr=scenario.eqr,
        enable_optional_seismic=scenario.enable_optional_seismic,
        include_oblique_wind=scenario.include_oblique_wind,
    )
    common = {
        "design_standard": standard,
        "pole_assembly": PoleAssembly(
            scenario.poles,
            base_elevation_m=scenario.base_elevation_m,
        ),
        "direct_objects": scenario.direct_objects,
        "overhead_wires": scenario.overhead_wires,
        "overdesign_factor": OverdesignFactor(
            value=scenario.pole_overdesign_factor
        ),
    }

    if scenario.design_standard in {1, 2, 6}:
        if scenario.k_value is None:
            raise ValueError(
                f"k_value wajib diisi untuk d_st = {scenario.design_standard}"
            )
        return Standard126CalculationWorkflow(
            **common,
            seismic_condition=SeismicCondition.ground(scenario.k_value),
        )

    if scenario.design_standard in {3, 4}:
        return Standard34CalculationWorkflow(
            **common,
            arm_assembly=scenario.arm_assembly,
            opening_parts=scenario.opening_parts,
            baseplates=scenario.baseplates,
        )

    if scenario.arm_assembly is None:
        raise ValueError(
            f"arm_assembly wajib diisi untuk d_st = {scenario.design_standard}"
        )

    workflow_by_standard = {
        5: Standard5CalculationWorkflow,
        7: Standard7CalculationWorkflow,
        9: Standard9CalculationWorkflow,
    }
    return workflow_by_standard[scenario.design_standard](
        **common,
        arm_assembly=scenario.arm_assembly,
    )


def run_manual_check(selected_d_st: int = SELECTED_D_ST) -> None:
    """Print only the selected standard's mapped output."""
    pprint(build_manual_output(selected_d_st).to_dict(), sort_dicts=False, width=140)


def build_manual_output(selected_d_st: int = SELECTED_D_ST):
    """Build the standard-controlled backend output for a manual scenario."""
    try:
        builder = SCENARIO_BUILDERS[int(selected_d_st)]
    except (KeyError, ValueError, TypeError):
        supported = ", ".join(str(code) for code in SCENARIO_BUILDERS)
        raise ValueError(f"SELECTED_D_ST harus salah satu dari: {supported}") from None

    scenario = builder()
    service = CalculationService(build_workflow(scenario))
    opening_part_results = ()
    baseplate_results = ()
    if scenario.design_standard == 3 and scenario.opening_parts:
        bundle = service.calculate_with_opening_parts(
            scenario.evaluated_positions_m
        )
        results = bundle.evaluated_position_results
        opening_part_results = bundle.opening_part_results
    else:
        results = service.calculate(scenario.evaluated_positions_m)
    if scenario.design_standard == 3 and scenario.baseplates:
        baseplate_bundle = service.calculate_with_baseplates(
            scenario.evaluated_positions_m
        )
        # Keep additional evaluation points requested by the opening workflow.
        if not opening_part_results:
            results = baseplate_bundle.evaluated_position_results
        baseplate_results = baseplate_bundle.baseplate_results
    mapper = StandardOutputMapperFactory.create(scenario.design_standard)
    if scenario.design_standard == 3:
        return mapper.map(
            Standard3OutputSource(
                calculation_results=results,
                poles=scenario.poles,
                direct_objects=scenario.direct_objects,
                overhead_wires=scenario.overhead_wires,
                arm_assembly=scenario.arm_assembly,
                opening_part_results=opening_part_results,
                base_elevation_m=scenario.base_elevation_m,
                baseplate_results=baseplate_results,
            )
        )
    return mapper.map()


def print_manual_output_json(selected_d_st: int = SELECTED_D_ST) -> None:
    """Print the selected standard output as backend-ready JSON."""
    print(
        json.dumps(
            build_manual_output(selected_d_st).to_dict(),
            ensure_ascii=True,
            indent=2,
        )
    )


def print_manual_numbered_output(selected_d_st: int = SELECTED_D_ST) -> None:
    """Print only the numbered PDF mapping in report-number order."""

    output = build_manual_output(selected_d_st)
    if output.numbered_output is None:
        print(
            json.dumps(
                {
                    "design_standard": output.design_standard,
                    "status": output.status,
                    "numbered_output": None,
                },
                ensure_ascii=True,
                indent=2,
            )
        )
        return
    print(
        json.dumps(
            {
                "design_standard": output.design_standard,
                "report_case": "CASE_3_ARM_AND_OVERHEAD_WIRE",
                "numbered_output": {
                    str(number): output.numbered_output[number]
                    for number in sorted(output.numbered_output)
                },
                "baseplate_numbered_outputs": [
                    {
                        "name": item["name"],
                        "baseplate_type": item["baseplate_type"],
                        "numbered_output": {
                            str(number): item["numbered_output"][number]
                            for number in sorted(item["numbered_output"])
                        },
                    }
                    for item in output.baseplates
                ],
                "opening_part_numbered_outputs": [
                    {
                        "name": item["name"],
                        "opening_type": item["opening_type"],
                        "report_profile": item["report_profile"],
                        "numbered_output": {
                            str(number): item["numbered_output"][number]
                            for number in sorted(item["numbered_output"])
                        },
                    }
                    for item in output.opening_parts
                ],
            },
            ensure_ascii=True,
            indent=2,
        )
    )


def print_opening_part_manual_check() -> None:
    """Print the integrated d_st=3 Opening Part results and report slots."""

    output = build_manual_output(3)
    print(json.dumps(
        {
            "design_standard": 3,
            "description": "Opening Part integrated manual check",
            "opening_parts": output.opening_parts,
        },
        ensure_ascii=True,
        indent=2,
    ))


def build_baseplate_report_reference_comparison() -> tuple[dict, ...]:
    """Compare four supplied d_st=3 report examples with current rules."""

    standard = DesignStandardFactory.create(3, structure_height_m=10.0)
    cases = (
        (
            Square4Rib4BoltBaseplate(
                "Square 4 Rib 4 Bolt - Report",
                350,
                250,
                25,
                24,
                18,
            ),
            5364.9,
            None,
            {"anchor_stress_n_mm2": 22.6, "plate_stress_n_mm2": 36.8},
        ),
        (
            Square8Rib4BoltBaseplate(
                "Square 8 Rib 4 Bolt - Report",
                350,
                250,
                28,
                24,
                18,
                45,
            ),
            35556.2,
            None,
            {"anchor_stress_n_mm2": 149.7, "plate_stress_n_mm2": 132.7},
        ),
        (
            Square8Rib8BoltBaseplate(
                "Square 8 Rib 8 Bolt - Report",
                1000,
                850,
                28,
                30,
                18,
                45,
            ),
            117865.1,
            None,
            {"anchor_stress_n_mm2": 68.7, "plate_stress_n_mm2": 138.2},
        ),
        (
            Round4Rib4BoltBaseplate(
                "Round 4 Rib 4 Bolt - Report",
                450,
                350,
                22,
                24,
                18,
            ),
            24977.5,
            175.0,
            {"anchor_stress_n_mm2": 105.8, "plate_stress_n_mm2": 168.0},
        ),
    )
    comparisons = []
    for baseplate, moment, pole_diameter, expected in cases:
        calculation = standard.baseplate_policy.calculate(
            Standard3BaseplateCalculationInput(
                baseplate=baseplate,
                max_combined_moment_nm=moment,
                pole_diameter_at_base_mm=pole_diameter,
            )
        )
        evaluation = Standard3BaseplateEvaluationResult(
            evaluated_position_m=0.0,
            source_wind_case_name="REPORT_REFERENCE",
            source_wind_direction_deg=90.0,
            evaluated_pole_name="REPORT_REFERENCE",
            pole_diameter_at_base_mm=(
                0.0 if pole_diameter is None else pole_diameter
            ),
            calculation=calculation,
        )
        mapped = Standard3OutputMapper.map_baseplate_result(evaluation)
        actual = {
            "anchor_stress_n_mm2": (
                calculation.anchor_bolt.tensile_check.stress_n_mm2
            ),
            "plate_stress_n_mm2": calculation.plate_check.stress_n_mm2,
        }
        comparisons.append({
            "baseplate_type": calculation.baseplate_type.value,
            "report_expected": expected,
            "python_actual": actual,
            "difference": {
                key: round(actual[key] - expected[key], 1)
                for key in expected
            },
            "output": mapped,
        })
    return tuple(comparisons)


def print_baseplate_report_reference_comparison() -> None:
    """Print report-versus-Python Baseplate values as JSON."""

    print(json.dumps(
        {"design_standard": 3, "baseplate_reference_cases": (
            build_baseplate_report_reference_comparison()
        )},
        ensure_ascii=True,
        indent=2,
    ))


def build_smart_opening_report_reference_comparison() -> dict:
    """Run the supplied Smart Opening VBA/report reference values."""

    standard = DesignStandardFactory.create(3, structure_height_m=10.0)
    calculation = standard.opening_part_policy.calculate(
        SmartOpeningPartInput(
            pole_diameter_mm=175,
            pole_thickness_mm=4.5,
            opening_width_mm=130,
            flat_bar_thickness_mm=6,
            flat_bar_length_mm=60,
            flat_bar_distance_mm=155,
            max_bending_moment_nm=10000,
            allowable_bending_n_mm2=235,
        )
    )
    section = calculation.section_properties
    expected = {
        "outer_distance_x_mm": 87.5,
        "outer_distance_y1_mm": 107.7,
        "outer_distance_y2_mm": 90.24,
        "moment_of_inertia_x_cm4": 1160.99,
        "moment_of_inertia_y_cm4": 975.24,
        "section_modulus_zx_cm3": 132.68,
        "section_modulus_zy1_cm3": 90.55,
        "section_modulus_zy2_cm3": 108.08,
        "governing_section_modulus_cm3": 90.55,
        "bending_stress_n_mm2": 110.4,
        "safety_factor": 0.47,
    }
    actual = {
        "outer_distance_x_mm": section.outer_distance_x_mm,
        "outer_distance_y1_mm": section.outer_distance_y1_mm,
        "outer_distance_y2_mm": section.outer_distance_y2_mm,
        "moment_of_inertia_x_cm4": section.moment_of_inertia_x_cm4,
        "moment_of_inertia_y_cm4": section.moment_of_inertia_y_cm4,
        "section_modulus_zx_cm3": section.section_modulus_zx_cm3,
        "section_modulus_zy1_cm3": section.section_modulus_zy1_cm3,
        "section_modulus_zy2_cm3": section.section_modulus_zy2_cm3,
        "governing_section_modulus_cm3": (
            section.governing_section_modulus_cm3
        ),
        "bending_stress_n_mm2": calculation.bending_stress_n_mm2,
        "safety_factor": calculation.safety_factor,
    }
    return {
        "design_standard": 3,
        "opening_type": "SMART",
        "report_expected": expected,
        "python_actual": actual,
        "difference": {
            key: round(actual[key] - expected[key], 3)
            for key in expected
        },
        "calculation": asdict(calculation),
    }


def print_smart_opening_report_reference_comparison() -> None:
    """Print Smart Opening report-versus-Python values as JSON."""

    print(json.dumps(
        build_smart_opening_report_reference_comparison(),
        ensure_ascii=True,
        indent=2,
    ))


def build_foundation_caisson_manual_inputs() -> tuple[FoundationCaissonInput, ...]:
    """Return the Round and Square d_st=3 inputs shown in the supplied image."""

    shared = {
        "horizontal_load_n": 3710.0,
        "combined_moment_nm": 18000.0,
        "width_a_mm": 1000.0,
        "width_b_mm": 1000.0,
        "depth_mm": 1500.0,
        "soil_n_value": 10.0,
        "soil_unit_weight_kn_m3": 17.0,
        "foundation_unit_weight_kn_m3": 23.0,
        "ground_reaction_coefficient_factor": 2.0,
    }
    return (
        FoundationCaissonInput(
            name="Round Type Caisson - Supplied Input",
            caisson_type=FoundationCaissonType.ROUND,
            **shared,
        ),
        FoundationCaissonInput(
            name="Square Type Caisson - Supplied Input",
            caisson_type=FoundationCaissonType.SQUARE,
            **shared,
        ),
    )


def build_foundation_caisson_manual_check() -> dict:
    """Validate and map the supplied Round and Square Caisson examples."""

    standard = DesignStandardFactory.create(3, structure_height_m=10.0)
    cases = []
    for calculation_input in build_foundation_caisson_manual_inputs():
        input_values = asdict(calculation_input)
        shortest_plan_size_mm = min(
            calculation_input.width_a_mm,
            calculation_input.width_b_mm,
        )
        size_rule_details = {
            "required_depth_rule": (
                "depth_mm / shortest_plan_size_mm >= 1 / 2"
            ),
            "actual_depth_to_short_side_ratio": (
                calculation_input.depth_mm / shortest_plan_size_mm
            ),
            "minimum_inclusive_depth_mm": 0.5 * shortest_plan_size_mm,
        }
        try:
            calculation = standard.foundation_caisson_policy.calculate(
                calculation_input
            )
        except ValueError as error:
            input_check = {
                "status": "INPUT_REJECTED",
                "message": str(error),
                **size_rule_details,
            }
            mapped_input_result = None
        else:
            input_check = {
                "status": "CALCULATED",
                **size_rule_details,
            }
            mapped_input_result = Standard3OutputMapper.map_foundation_caisson_result(
                Standard3FoundationCaissonEvaluationResult(
                    evaluated_position_m=0.0,
                    source_wind_case_name="MANUAL_INPUT",
                    source_wind_direction_deg=90.0,
                    calculation=calculation,
                )
            )

        recommendation = standard.foundation_caisson_policy.recommend(
            calculation_input
        )
        mapped_recommendation = Standard3OutputMapper.map_foundation_caisson_result(
            Standard3FoundationCaissonEvaluationResult(
                evaluated_position_m=0.0,
                source_wind_case_name="RECOMMENDATION",
                source_wind_direction_deg=90.0,
                calculation=recommendation.result,
            )
        )
        cases.append({
            "supplied_input": input_values,
            "input_size_check": input_check,
            "input_size_output": mapped_input_result,
            "recommended_size_output": mapped_recommendation,
            "recommendation_search": {
                "target_safety_factor": recommendation.target_safety_factor,
                "plan_size_increment_mm": (
                    recommendation.plan_size_increment_mm
                ),
                "depth_increment_mm": recommendation.depth_increment_mm,
                "calculation_count": recommendation.calculation_count,
            },
        })
    return {
        "design_standard": 3,
        "description": "Foundation Caisson manual check",
        "cases": tuple(cases),
    }


def print_foundation_caisson_manual_check() -> None:
    """Print Round and Square Caisson mapping as readable JSON."""

    print(json.dumps(
        build_foundation_caisson_manual_check(),
        ensure_ascii=False,
        indent=2,
        default=str,
    ))


def _parse_cli_arguments():
    parser = argparse.ArgumentParser(
        description="Run a design-standard manual calculation or report mapping."
    )
    parser.add_argument(
        "--d-st",
        type=int,
        default=SELECTED_D_ST,
        choices=tuple(SCENARIO_BUILDERS),
        help="Design-standard code to run.",
    )
    parser.add_argument(
        "--output",
        choices=(
            "calculation",
            "report-json",
            "numbered-output",
            "opening-parts",
            "baseplate-reference",
            "smart-opening-reference",
            "foundation-caisson",
        ),
        default="calculation",
        help=(
            "calculation prints engineering results; report-json prints the "
            "complete backend payload; numbered-output prints PDF slots only."
        ),
    )
    return parser.parse_args()


if __name__ == "__main__":
    arguments = _parse_cli_arguments()
    try:
        if arguments.output == "report-json":
            print_manual_output_json(arguments.d_st)
        elif arguments.output == "numbered-output":
            print_manual_numbered_output(arguments.d_st)
        elif arguments.output == "opening-parts":
            if arguments.d_st != 3:
                raise ValueError("opening-parts hanya tersedia untuk d_st = 3")
            print_opening_part_manual_check()
        elif arguments.output == "baseplate-reference":
            if arguments.d_st != 3:
                raise ValueError("Baseplate reference comparison is only for d_st = 3")
            print_baseplate_report_reference_comparison()
        elif arguments.output == "smart-opening-reference":
            if arguments.d_st != 3:
                raise ValueError("Smart Opening reference is only for d_st = 3")
            print_smart_opening_report_reference_comparison()
        elif arguments.output == "foundation-caisson":
            if arguments.d_st != 3:
                raise ValueError(
                    "Foundation Caisson manual check is only for d_st = 3"
                )
            print_foundation_caisson_manual_check()
        else:
            run_manual_check(arguments.d_st)
    except ManualInputNotConfiguredError as error:
        print(error)
