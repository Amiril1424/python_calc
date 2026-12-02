"""Standalone backend simulation for the d_st=3 Arm + OHW report case.

This module intentionally does not depend on ``manual_check.py``. Backend
developers can use it as an executable example of the complete path from
domain input to the JSON-ready report mapping.

Run from the ``python_calc`` directory::

    python standard_3_backend_simulation.py
"""

from dataclasses import dataclass
import json

from application.calculation_service import CalculationService
from application.output import (
    Standard3Output,
    Standard3OutputSource,
    StandardOutputMapperFactory,
)
from calculation.pole_assembly import PoleAssembly
from calculation.result import Standard34CalculationResult
from calculation.standard_34_workflow import Standard34CalculationWorkflow
from domain.arm import Arm, ArmAssembly, ArmLoadObject, ArmPart
from domain.loads import OverdesignFactor
from domain.overhead_wire import OverheadWire
from domain.pole import PoleObject
from domain.standards import DesignStandardFactory


@dataclass(frozen=True)
class Standard3ArmOhwSimulationInput:
    """Complete confirmed input context for the target report case."""

    evaluated_positions_m: tuple[float, ...]
    poles: tuple[PoleObject, ...]
    overhead_wires: tuple[OverheadWire, ...]
    arm_assembly: ArmAssembly
    pole_overdesign_factor: float = 1.0


@dataclass(frozen=True)
class Standard3ArmOhwSimulationResult:
    """Calculation results and mapped report output from the same run."""

    calculation_results: tuple[Standard34CalculationResult, ...]
    report_output: Standard3Output

    def to_dict(self) -> dict:
        """Return the exact JSON-ready object consumed by a backend route."""

        return self.report_output.to_dict()

    def to_json(self, *, indent: int = 2) -> str:
        """Serialize the report-ready object without changing its values."""

        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)


def build_standard_3_arm_ohw_input() -> Standard3ArmOhwSimulationInput:
    """Build the Pole + Arm + Arm Object + OHW input shown in the reference."""

    poles = (
        # Pole top elevations are cumulative from the structure base.
        PoleObject(
            name="Pole-2",
            pole_type="Straight",
            diameter_lower_mm=175.0,
            diameter_upper_mm=175.0,
            thickness_lower_mm=4.0,
            thickness_upper_mm=4.0,
            material="STK400",
            top_elevation_m=0.1,
        ),
        PoleObject(
            name="Pole-1",
            pole_type="Taper",
            diameter_lower_mm=175.0,
            diameter_upper_mm=75.0,
            thickness_lower_mm=4.0,
            thickness_upper_mm=4.0,
            material="STK400",
            top_elevation_m=10.1,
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
                    installation_height_m=10.1,
                    fixed_angle_deg=0.0,
                ),
                mounted_objects=(
                    ArmLoadObject(
                        name="AO-11",
                        object_type="Omni",
                        front_area_m2=0.13,
                        side_area_m2=0.13,
                        mass_per_unit_kg=14.0,
                        horizontal_load_distance_m=0.18,
                        base_wind_coefficient=1.0,
                        quantity=1,
                    ),
                ),
            ),
        )
    )
    overhead_wires = (
        OverheadWire(
            name="OHW-1 DV3.2-2C",
            mass_per_length_kg_m=0.19,
            diameter_mm=11.5,
            elevation_m=6.0,
            span_length_m=10.0,
            sag_ratio_percent=3.0,
            base_wind_coefficient=1.0,
            fixed_angle_deg=0.0,
            vertical_angle_deg=0.0,
        ),
    )
    return Standard3ArmOhwSimulationInput(
        evaluated_positions_m=(0.0,),
        poles=poles,
        overhead_wires=overhead_wires,
        arm_assembly=arm_assembly,
    )


def run_standard_3_arm_ohw_simulation(
    simulation_input: Standard3ArmOhwSimulationInput | None = None,
) -> Standard3ArmOhwSimulationResult:
    """Calculate the structure and map the result to the d_st=3 report DTO."""

    value = simulation_input or build_standard_3_arm_ohw_input()
    structure_height_m = max(pole.top_elevation_m for pole in value.poles)
    standard = DesignStandardFactory.create(
        design_standard=3,
        structure_height_m=structure_height_m,
        include_oblique_wind=False,
    )
    workflow = Standard34CalculationWorkflow(
        design_standard=standard,
        pole_assembly=PoleAssembly(value.poles),
        overhead_wires=value.overhead_wires,
        arm_assembly=value.arm_assembly,
        overdesign_factor=OverdesignFactor(value.pole_overdesign_factor),
    )
    calculation_results = CalculationService(workflow).calculate(
        value.evaluated_positions_m
    )
    mapper = StandardOutputMapperFactory.create(3)
    report_output = mapper.map(
        Standard3OutputSource(
            calculation_results=calculation_results,
            poles=value.poles,
            overhead_wires=value.overhead_wires,
            arm_assembly=value.arm_assembly,
        )
    )
    return Standard3ArmOhwSimulationResult(
        calculation_results=calculation_results,
        report_output=report_output,
    )


def generate_standard_3_arm_ohw_report_payload() -> dict:
    """Convenience entry point for a backend controller or API route."""

    return run_standard_3_arm_ohw_simulation().to_dict()


if __name__ == "__main__":
    print(run_standard_3_arm_ohw_simulation().to_json())
