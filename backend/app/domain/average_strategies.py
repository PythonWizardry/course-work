from enum import StrEnum


class AverageStrategyName(StrEnum):
    """Value of the `average_strategy` system setting: which formula calculates the average."""

    SIMPLE = "simple"
    CREDIT_WEIGHTED = "credit_weighted"
    SEMESTER = "semester"
