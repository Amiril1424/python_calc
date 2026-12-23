"""d_st=7 Square Foundation Caisson formula location."""

from domain.foundation_caisson import FoundationCaissonType

from .base import NewJILFoundationCaissonTypeCalculator


class NewJILSquareFoundationCaissonCalculator(
    NewJILFoundationCaissonTypeCalculator
):
    """Placeholder for the future significant-figure Square method."""

    @property
    def caisson_type(self) -> FoundationCaissonType:
        return FoundationCaissonType.SQUARE
