"""Upgrade message configuration for Charcoal."""

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from .base import SpiffyConfig


class UpgradeMessage(BaseModel):
    """Upgrade message data."""

    model_config = ConfigDict(populate_by_name=True)

    contents: str
    cli_version: str = Field(..., alias="cliVersion")


class UpgradeMessageConfigModel(BaseModel):
    """Schema for upgrade message configuration file (~/.graphite_upgrade_message).

    This configuration stores upgrade messages to display to users.
    """

    model_config = ConfigDict(populate_by_name=True)

    message: UpgradeMessage | None = None


class UpgradeMessageConfig:
    """Upgrade message configuration manager.

    This class wraps SpiffyConfig and provides convenient methods for managing
    upgrade messages. The config file is automatically removed when it becomes empty.
    """

    def __init__(self, path_override: str | None = None):
        """Initialize upgrade message configuration.

        Args:
            path_override: Optional absolute path override for config location.
        """
        self._config = SpiffyConfig.load(
            model_class=UpgradeMessageConfigModel,
            locations=[(".graphite_upgrade_message", "USER_HOME")],
            initialize_fn=lambda: {"message": None},
            path_override=path_override,
            remove_if_empty=True,
            remove_if_invalid=False,
        )

    @property
    def data(self) -> UpgradeMessageConfigModel:
        """Get the underlying configuration model."""
        return self._config.data

    @property
    def path(self):
        """Get the path to the configuration file."""
        return self._config.path

    def update(self, mutator):
        """Update configuration and persist to disk."""
        self._config.update(mutator)

    def delete(self):
        """Delete the configuration file."""
        self._config.delete()

    @classmethod
    def load(cls, path_override: str | None = None) -> "UpgradeMessageConfig":
        """Load upgrade message config, creating with defaults if not exist.

        Args:
            path_override: Optional absolute path override for config location.

        Returns:
            UpgradeMessageConfig instance.
        """
        return cls(path_override=path_override)

    @classmethod
    def load_if_exists(
        cls, path_override: str | None = None
    ) -> Optional["UpgradeMessageConfig"]:
        """Load upgrade message configuration only if the file exists.

        Args:
            path_override: Optional absolute path override for config location.

        Returns:
            UpgradeMessageConfig instance if file exists, None otherwise.
        """
        config = SpiffyConfig.load_if_exists(
            model_class=UpgradeMessageConfigModel,
            locations=[(".graphite_upgrade_message", "USER_HOME")],
            initialize_fn=lambda: {"message": None},
            path_override=path_override,
            remove_if_empty=True,
            remove_if_invalid=False,
        )
        if config is None:
            return None

        # Create an UpgradeMessageConfig instance and inject the loaded SpiffyConfig
        instance = cls.__new__(cls)
        instance._config = config
        return instance
