"""d_st=3 Stress Relief Opening calculation."""

from typing import Any

from domain.opening_part import OpeningPartType

from .base import Standard3OpeningTypeCalculator


class StressReliefOpeningPartCalculator(Standard3OpeningTypeCalculator):
    """Formula extension point for Stress Relief Opening."""

    @property
    def opening_type(self) -> OpeningPartType:
        return OpeningPartType.STRESS_RELIEF

    def calculate(self, calculation_input: Any) -> Any:
        self._formula_not_supplied()

