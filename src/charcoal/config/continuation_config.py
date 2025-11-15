"""Continuation/state configuration for Charcoal."""

from typing import Any, Optional

from pydantic import BaseModel, Field

from charcoal.config.base import SpiffyConfig
from charcoal.utils.paths import get_continuation_config_path


class ContinuationConfigData(BaseModel):
    """Pydantic model for continuation/state data.

    This stores the state of interrupted operations (like rebase)
    so they can be continued later.
    """

    # Command that was interrupted
    command: str | None = None

    # Arguments to the command
    args: list[str] = Field(default_factory=list)

    # Additional state data (flexible for different commands)
    state: dict[str, Any] = Field(default_factory=dict)


class ContinuationConfig(SpiffyConfig[ContinuationConfigData]):
    """Continuation/state configuration manager.

    Manages interrupted operation state stored in .gtcontinue
    This file is used to resume operations after conflicts or interruptions.
    """

    model_class = ContinuationConfigData
    remove_if_empty = True  # Always remove when empty
    remove_if_invalid = True  # Remove and reset on validation errors

    @classmethod
    def get_file_path(cls):
        """Get the file path for continuation config.

        This is a method instead of a class variable because it depends on
        the git repository location, which may not be available at class definition time.
        """
        return get_continuation_config_path()

    @classmethod
    def load(cls) -> "ContinuationConfig":
        """Load continuation configuration from disk or create with defaults.

        Returns:
            A ContinuationConfig instance with loaded or default data.
        """
        cls.file_path = cls.get_file_path()
        return super().load()

    @classmethod
    def load_if_exists(cls) -> Optional["ContinuationConfig"]:
        """Load continuation configuration from disk if it exists.

        Returns:
            A ContinuationConfig instance if the file exists, None otherwise.
        """
        cls.file_path = cls.get_file_path()
        return super().load_if_exists()

    @classmethod
    def get_default_data(cls) -> ContinuationConfigData:
        """Get default continuation configuration.

        Returns:
            ContinuationConfigData with no continuation state.
        """
        return ContinuationConfigData()

    def has_continuation(self) -> bool:
        """Check if there is a continuation state.

        Returns:
            True if there is a continuation command, False otherwise.
        """
        return self.data.command is not None

    def get_command(self) -> str | None:
        """Get the continuation command.

        Returns:
            The command to continue, or None if no continuation.
        """
        return self.data.command

    def get_args(self) -> list[str]:
        """Get the continuation command arguments.

        Returns:
            List of arguments for the continuation command.
        """
        return self.data.args or []

    def get_state(self, key: str, default: Any = None) -> Any:
        """Get a state value.

        Args:
            key: The state key.
            default: Default value if key doesn't exist.

        Returns:
            The state value or default.
        """
        if not self.data.state:
            return default
        return self.data.state.get(key, default)

    def set_continuation(
        self, command: str, args: list[str], state: dict[str, Any] | None = None
    ) -> None:
        """Set the continuation state.

        Args:
            command: The command to continue.
            args: Arguments for the command.
            state: Additional state data.
        """
        self.update(
            command=command,
            args=args,
            state=state or {},
        )

    def clear(self) -> None:
        """Clear the continuation state and remove the file."""
        self.delete()
