"""d_st=7 Round Foundation Caisson formula location."""

from domain.foundation_caisson import FoundationCaissonType

from .base import NewJILFoundationCaissonTypeCalculator


class NewJILRoundFoundationCaissonCalculator(
    NewJILFoundationCaissonTypeCalculator
):
    """Placeholder for the future significant-figure Round method."""

    @property
    def caisson_type(self) -> FoundationCaissonType:
        return FoundationCaissonType.ROUND
