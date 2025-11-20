"""Upgrade message configuration for Charcoal."""

from typing import Optional

from pydantic import BaseModel, Field

from .base import SpiffyConfig


class UpgradeMessage(BaseModel):
    """Upgrade message data."""

    contents: str
    cli_version: str = Field(alias="cliVersion")

    model_config = {"populate_by_name": True}


class UpgradeMessageConfigData(BaseModel):
    """Schema for upgrade message configuration data."""

    message: Optional[UpgradeMessage] = None


class UpgradeMessageConfig(SpiffyConfig[UpgradeMessageConfigData]):
    """Upgrade message configuration manager."""

    @classmethod
    def load(
        cls,
        path_override: Optional[str] = None,
    ) -> "UpgradeMessageConfig":
        """
        Load upgrade message config from disk or initialize with defaults.

        Args:
            path_override: Optional absolute path override

        Returns:
            An UpgradeMessageConfig instance
        """
        return super().load(
            model_class=UpgradeMessageConfigData,
            default_locations=[(".graphite_upgrade_message", "USER_HOME")],
            initialize=lambda: {"message": None},
            path_override=path_override,
            remove_if_empty=True,
            remove_if_invalid=False,
        )

    @classmethod
    def load_if_exists(
        cls,
        path_override: Optional[str] = None,
    ) -> Optional["UpgradeMessageConfig"]:
        """
        Load upgrade message config from disk only if it exists.

        Args:
            path_override: Optional absolute path override

        Returns:
            An UpgradeMessageConfig instance if the file exists, None otherwise
        """
        return super().load_if_exists(
            model_class=UpgradeMessageConfigData,
            default_locations=[(".graphite_upgrade_message", "USER_HOME")],
            initialize=lambda: {"message": None},
            path_override=path_override,
            remove_if_empty=True,
            remove_if_invalid=False,
        )
