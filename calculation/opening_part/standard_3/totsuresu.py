"""d_st=3 Totsuresu Opening calculation."""

from typing import Any

from domain.opening_part import OpeningPartType

from .base import Standard3OpeningTypeCalculator


class TotsuresuOpeningPartCalculator(Standard3OpeningTypeCalculator):
    """Formula extension point for Totsuresu Opening."""

    @property
    def opening_type(self) -> OpeningPartType:
        return OpeningPartType.TOTSURESU

    def calculate(self, calculation_input: Any) -> Any:
        self._formula_not_supplied()

