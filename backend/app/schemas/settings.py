from pydantic import BaseModel, Field

from app.domain.average_strategies import AverageStrategyName


class SettingsRead(BaseModel):
    pass_threshold: int
    average_strategy: AverageStrategyName


class SettingsUpdate(BaseModel):
    """Body of PUT /settings (both settings are replaced)."""

    pass_threshold: int = Field(ge=1, le=100, description="Minimum score to pass (1-100)")
    average_strategy: AverageStrategyName
