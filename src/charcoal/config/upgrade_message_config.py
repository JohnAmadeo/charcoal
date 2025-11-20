"""Upgrade message configuration management."""

from typing import Optional

from pydantic import BaseModel, Field

from charcoal.config.base import SpiffyConfig


class UpgradeMessage(BaseModel):
    """Upgrade message data."""

    contents: str
    cli_version: str = Field(alias="cliVersion")

    class Config:
        populate_by_name = True


class UpgradeMessageConfigData(BaseModel):
    """Upgrade message configuration data model."""

    message: Optional[UpgradeMessage] = None


class UpgradeMessageConfig:
    """Upgrade message configuration management.

    This wraps a SpiffyConfig instance and provides storage for temporary
    upgrade notification messages. The file is automatically removed when empty.
    """

    def __init__(self, config: SpiffyConfig[UpgradeMessageConfigData]):
        """Initialize UpgradeMessageConfig wrapper.

        Args:
            config: The underlying SpiffyConfig instance.
        """
        self._config = config

    @property
    def data(self) -> UpgradeMessageConfigData:
        """Get the current configuration data."""
        return self._config.data

    @property
    def path(self) -> str:
        """Get the path to the configuration file."""
        return str(self._config.path)

    def update(self, mutator):
        """Update the configuration data.

        Args:
            mutator: Function that modifies the data model.
        """
        self._config.update(mutator)

    def delete(self):
        """Delete the configuration file."""
        self._config.delete()

    @classmethod
    def load(cls, override_path: Optional[str] = None) -> "UpgradeMessageConfig":
        """Load upgrade message configuration from disk or create with defaults.

        Args:
            override_path: Optional override path.

        Returns:
            An UpgradeMessageConfig instance.
        """
        config = SpiffyConfig.load(
            model_class=UpgradeMessageConfigData,
            locations=[(".graphite_upgrade_message", "USER_HOME")],
            default_factory=lambda: {},
            override_path=override_path,
            remove_if_empty=True,  # Auto-cleanup when empty
            remove_if_invalid=False,
        )
        return cls(config)

    @classmethod
    def load_if_exists(
        cls, override_path: Optional[str] = None
    ) -> Optional["UpgradeMessageConfig"]:
        """Load upgrade message configuration only if it exists.

        Args:
            override_path: Optional override path.

        Returns:
            An UpgradeMessageConfig instance if the file exists, None otherwise.
        """
        config = SpiffyConfig.load_if_exists(
            model_class=UpgradeMessageConfigData,
            locations=[(".graphite_upgrade_message", "USER_HOME")],
            default_factory=lambda: {},
            override_path=override_path,
            remove_if_empty=True,
            remove_if_invalid=False,
        )
        return cls(config) if config else None
