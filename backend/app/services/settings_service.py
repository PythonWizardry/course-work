from app.domain.average_strategies import (
    AverageStrategyName,
    IAverageStrategy,
    create_average_strategy,
)
from app.models import SystemSetting, User
from app.repositories import IRepository

PASS_THRESHOLD = "pass_threshold"
AVERAGE_STRATEGY = "average_strategy"

# key -> (default value, description). Used when a row is missing, and by seed.py.
DEFAULT_SETTINGS = {
    PASS_THRESHOLD: ("60", "Minimum score (0-100) to pass a credit or exam"),
    AVERAGE_STRATEGY: (
        AverageStrategyName.CREDIT_WEIGHTED.value,
        "Average grade formula: simple | credit_weighted | semester",
    ),
}


class SettingsService:
    """Typed access to the key-value system settings."""

    def __init__(self, settings: IRepository[SystemSetting]) -> None:
        self.settings = settings

    def pass_threshold(self) -> int:
        return int(self._value(PASS_THRESHOLD))

    def average_strategy_name(self) -> AverageStrategyName:
        return AverageStrategyName(self._value(AVERAGE_STRATEGY))

    def average_strategy(self) -> IAverageStrategy:
        return create_average_strategy(self.average_strategy_name())

    def update(
        self, pass_threshold: int, average_strategy: AverageStrategyName, updated_by: User
    ) -> None:
        self._set(PASS_THRESHOLD, str(pass_threshold), updated_by)
        self._set(AVERAGE_STRATEGY, average_strategy.value, updated_by)

    def _find(self, key: str) -> SystemSetting | None:
        # The primary key is the string `key`, so look it up with a filter.
        found = self.settings.list(key=key)
        return found[0] if found else None

    def _value(self, key: str) -> str:
        setting = self._find(key)
        return setting.value if setting is not None else DEFAULT_SETTINGS[key][0]

    def _set(self, key: str, value: str, updated_by: User) -> None:
        setting = self._find(key)
        if setting is None:
            self.settings.add(
                SystemSetting(
                    key=key,
                    value=value,
                    description=DEFAULT_SETTINGS[key][1],
                    updated_by=updated_by,
                )
            )
        else:
            setting.value = value
            setting.updated_by = updated_by
