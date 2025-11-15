"""Upgrade message configuration for Charcoal."""


from pydantic import BaseModel

from charcoal.config.base import SpiffyConfig
from charcoal.utils.paths import get_upgrade_message_config_path


class UpgradeMessageConfigData(BaseModel):
    """Pydantic model for upgrade message data."""

    # Last shown message
    last_message: str | None = None
    last_version: str | None = None
    last_shown_date: str | None = None

    # Snooze tracking
    snoozed_until: str | None = None


class UpgradeMessageConfig(SpiffyConfig[UpgradeMessageConfigData]):
    """Upgrade message configuration manager.

    Manages upgrade notification tracking stored in ~/.graphite_upgrade_message
    """

    model_class = UpgradeMessageConfigData
    file_path = get_upgrade_message_config_path()
    remove_if_empty = True  # Remove when empty
    remove_if_invalid = True  # Remove and reset on validation errors

    @classmethod
    def get_default_data(cls) -> UpgradeMessageConfigData:
        """Get default upgrade message configuration.

        Returns:
            UpgradeMessageConfigData with no messages shown.
        """
        return UpgradeMessageConfigData()

    def has_shown_message(self, message: str, version: str) -> bool:
        """Check if a specific message has been shown.

        Args:
            message: The message text.
            version: The version string.

        Returns:
            True if this exact message/version has been shown, False otherwise.
        """
        return self.data.last_message == message and self.data.last_version == version

    def is_snoozed(self, current_date: str) -> bool:
        """Check if upgrade messages are currently snoozed.

        Args:
            current_date: ISO date string for the current date.

        Returns:
            True if messages are snoozed until a future date, False otherwise.
        """
        if not self.data.snoozed_until:
            return False
        return current_date < self.data.snoozed_until

    def mark_shown(self, message: str, version: str, date: str) -> None:
        """Mark a message as shown.

        Args:
            message: The message text.
            version: The version string.
            date: ISO date string when the message was shown.
        """
        self.update(last_message=message, last_version=version, last_shown_date=date)

    def snooze_until(self, date: str) -> None:
        """Snooze upgrade messages until a specific date.

        Args:
            date: ISO date string until which to snooze messages.
        """
        self.update(snoozed_until=date)

    def clear_snooze(self) -> None:
        """Clear the snooze setting."""
        self.update(snoozed_until=None)
