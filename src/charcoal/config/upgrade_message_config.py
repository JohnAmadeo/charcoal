"""Upgrade message configuration for Charcoal."""

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from .base import DefaultLocation, SpiffyConfig


class UpgradeMessage(BaseModel):
    """Upgrade message data."""
    model_config = ConfigDict(populate_by_name=True)

    contents: str
    cli_version: str = Field(alias="cliVersion")


class UpgradeMessageConfigData(BaseModel):
    """Schema for upgrade message configuration data."""
    message: Optional[UpgradeMessage] = None


class UpgradeMessageConfig(SpiffyConfig[UpgradeMessageConfigData]):
    """Upgrade message configuration manager."""

    def __init__(self):
        """Initialize upgrade message configuration."""
        super().__init__(
            model_class=UpgradeMessageConfigData,
            default_locations=[
                DefaultLocation(
                    relative_path=".graphite_upgrade_message",
                    relative_to="USER_HOME"
                )
            ],
            remove_if_empty=True,
            remove_if_invalid=False,
        )


def load_upgrade_message_config(path_override: Optional[str] = None) -> UpgradeMessageConfig:
    """
    Load the upgrade message configuration.

    Args:
        path_override: Optional path override

    Returns:
        Loaded UpgradeMessageConfig instance
    """
    config = UpgradeMessageConfig()
    config.load(path_override)
    return config


def load_upgrade_message_config_if_exists(
    path_override: Optional[str] = None
) -> Optional[UpgradeMessageConfig]:
    """
    Load the upgrade message configuration if it exists.

    Args:
        path_override: Optional path override

    Returns:
        Loaded UpgradeMessageConfig instance, or None if file doesn't exist
    """
    config = UpgradeMessageConfig()
    return config.load_if_exists(path_override)
