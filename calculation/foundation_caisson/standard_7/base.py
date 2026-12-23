"""Shared skeleton for one d_st=7 Foundation Caisson shape."""

from abc import ABC, abstractmethod
from typing import Any

from calculation.rounding import RoundingPolicy
from domain.foundation_caisson import FoundationCaissonType


class NewJILFoundationCaissonTypeCalculator(ABC):
    """Extension point for a New JIL significant-figure Caisson formula."""

    def __init__(self, rounding_policy: RoundingPolicy) -> None:
        self.rounding_policy = rounding_policy

    @property
    @abstractmethod
    def caisson_type(self) -> FoundationCaissonType:
        """Return the Caisson shape handled by this calculator."""

    def calculate(self, calculation_input: Any) -> Any:
        raise NotImplementedError(
            f"{self.caisson_type.value} Foundation Caisson formula for "
            "d_st = 7 has not been supplied yet"
        )
