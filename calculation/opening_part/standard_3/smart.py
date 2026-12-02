"""d_st=3 Smart Opening calculation."""

from typing import Any

from domain.opening_part import OpeningPartType

from .base import Standard3OpeningTypeCalculator


class SmartOpeningPartCalculator(Standard3OpeningTypeCalculator):
    """Formula extension point for Smart Opening."""

    @property
    def opening_type(self) -> OpeningPartType:
        return OpeningPartType.SMART

    def calculate(self, calculation_input: Any) -> Any:
        self._formula_not_supplied()

