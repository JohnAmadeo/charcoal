"""Continuation/state configuration management."""

from typing import Optional

from pydantic import BaseModel, Field

from charcoal.config.base import SpiffyConfig


class ContinuationConfigData(BaseModel):
    """Continuation configuration data model.

    Used to persist state when Graphite is interrupted by merge conflicts,
    allowing operations to be resumed with `gt continue`.
    """

    branches_to_sync: list[str] = Field(default_factory=list, alias="branchesToSync")
    branches_to_restack: list[str] = Field(default_factory=list, alias="branchesToRestack")
    current_branch_override: Optional[str] = Field(default=None, alias="currentBranchOverride")
    rebased_branch_base: Optional[str] = Field(default=None, alias="rebasedBranchBase")

    class Config:
        populate_by_name = True


class ContinuationConfig:
    """Continuation configuration management.

    This wraps a SpiffyConfig instance and provides storage for operation
    recovery state. The file is automatically removed when empty or invalid.
    """

    def __init__(self, config: SpiffyConfig[ContinuationConfigData]):
        """Initialize ContinuationConfig wrapper.

        Args:
            config: The underlying SpiffyConfig instance.
        """
        self._config = config

    @property
    def data(self) -> ContinuationConfigData:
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
    def load(cls, override_path: Optional[str] = None) -> "ContinuationConfig":
        """Load continuation configuration from disk or create with defaults.

        Args:
            override_path: Optional override path.

        Returns:
            A ContinuationConfig instance.

        Raises:
            PreconditionsFailedError: If not in a git repository.
        """
        config = SpiffyConfig.load(
            model_class=ContinuationConfigData,
            locations=[(".gtcontinue", "REPO")],
            default_factory=lambda: {},
            override_path=override_path,
            remove_if_empty=True,  # Auto-cleanup after successful continuation
            remove_if_invalid=True,  # Auto-cleanup on invalid data
        )
        return cls(config)

    @classmethod
    def load_if_exists(cls, override_path: Optional[str] = None) -> Optional["ContinuationConfig"]:
        """Load continuation configuration only if it exists.

        Args:
            override_path: Optional override path.

        Returns:
            A ContinuationConfig instance if the file exists, None otherwise.
        """
        config = SpiffyConfig.load_if_exists(
            model_class=ContinuationConfigData,
            locations=[(".gtcontinue", "REPO")],
            default_factory=lambda: {},
            override_path=override_path,
            remove_if_empty=True,
            remove_if_invalid=True,
        )
        return cls(config) if config else None
