"""Upgrade message configuration management for Charcoal."""

from typing import Optional

from pydantic import BaseModel, Field

from charcoal.config.base import ConfigFactory


class UpgradeMessage(BaseModel):
    """Upgrade message data."""

    contents: str
    cli_version: str = Field(alias="cliVersion")

    class Config:
        populate_by_name = True


class UpgradeMessageConfigData(BaseModel):
    """Schema for upgrade message configuration."""

    message: Optional[UpgradeMessage] = None

    class Config:
        populate_by_name = True


class UpgradeMessageConfigHelpers:
    """Helper functions for upgrade message configuration."""

    def __init__(self, data: UpgradeMessageConfigData):
        """Initialize with config data."""
        self.data = data


def create_upgrade_message_config_factory() -> (
    ConfigFactory[UpgradeMessageConfigData, UpgradeMessageConfigHelpers]
):
    """Create a factory for upgrade message configuration."""
    return ConfigFactory(
        model_class=UpgradeMessageConfigData,
        default_locations=[
            (".graphite_upgrade_message", "HOME"),
        ],
        initialize=lambda: {"message": None},
        helper_functions=lambda data: UpgradeMessageConfigHelpers(data),
        remove_if_empty=True,
        remove_if_invalid=False,
    )


# Global factory instance
upgrade_message_config_factory = create_upgrade_message_config_factory()
