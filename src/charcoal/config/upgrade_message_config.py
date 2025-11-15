"""Upgrade message configuration for Charcoal."""

from pydantic import BaseModel, Field

from charcoal.config.base import SpiffyConfig


class UpgradeMessage(BaseModel):
    """Upgrade message data."""

    contents: str
    cli_version: str = Field(alias="cliVersion")

    model_config = {"populate_by_name": True}


class UpgradeMessageConfigData(BaseModel):
    """Upgrade message configuration data model."""

    message: UpgradeMessage | None = None

    model_config = {"populate_by_name": True}


class UpgradeMessageConfig(SpiffyConfig[UpgradeMessageConfigData]):
    """Upgrade message configuration.

    This config stores upgrade notifications to be shown to users
    on subsequent CLI runs. The file is automatically removed when
    empty (after the message is displayed and cleared).
    """

    @classmethod
    def load(cls, override_path: str | None = None) -> "UpgradeMessageConfig":
        """Load upgrade message configuration from disk or initialize with defaults.

        Args:
            override_path: Optional path override.

        Returns:
            An UpgradeMessageConfig instance.
        """
        spf = super().load(
            model_class=UpgradeMessageConfigData,
            initialize=lambda: {},
            default_locations=[(".graphite_upgrade_message", "USER_HOME")],
            override_path=override_path,
            remove_if_empty=True,  # Auto-delete when empty
            remove_if_invalid=False,
        )
        return cls(
            data=spf.data,
            path=spf.path,
            model_class=UpgradeMessageConfigData,
            remove_if_empty=True,
        )

    @classmethod
    def load_if_exists(cls, override_path: str | None = None) -> "UpgradeMessageConfig | None":
        """Load upgrade message configuration only if it exists.

        Args:
            override_path: Optional path override.

        Returns:
            An UpgradeMessageConfig instance if the file exists, None otherwise.
        """
        spf = super().load_if_exists(
            model_class=UpgradeMessageConfigData,
            initialize=lambda: {},
            default_locations=[(".graphite_upgrade_message", "USER_HOME")],
            override_path=override_path,
            remove_if_empty=True,
            remove_if_invalid=False,
        )
        if spf is None:
            return None
        return cls(
            data=spf.data,
            path=spf.path,
            model_class=UpgradeMessageConfigData,
            remove_if_empty=True,
        )
