"""Continue/state configuration for Charcoal."""

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from .base import SpiffyConfig


class ContinuationConfigModel(BaseModel):
    """Schema for continuation configuration file (.gtcontinue).

    After Graphite is interrupted by a merge conflict, upon continuing, there
    are 3 main things we need to do, in the following order:

    1) Complete the original rebase operation.
    2) Sync any remaining branches from remote.
    3) Restack any remaining branches that were queued.

    This configuration persists the queue of branches to be restacked,
    the current branch override, and the rebased branch base.
    """

    model_config = ConfigDict(populate_by_name=True)

    branches_to_sync: list[str] = Field(default=[], alias="branchesToSync")
    branches_to_restack: list[str] = Field(default=[], alias="branchesToRestack")
    current_branch_override: str | None = Field(None, alias="currentBranchOverride")
    rebased_branch_base: str | None = Field(None, alias="rebasedBranchBase")


class ContinuationConfig:
    """Continuation configuration manager.

    This class wraps SpiffyConfig and provides convenient methods for managing
    continuation state. The config file is automatically removed when it becomes
    empty and is also automatically removed if invalid (corrupted).
    """

    def __init__(self, path_override: str | None = None):
        """Initialize continuation configuration.

        Args:
            path_override: Optional absolute path override for config location.
        """
        self._config = SpiffyConfig.load(
            model_class=ContinuationConfigModel,
            locations=[(".gtcontinue", "REPO")],
            initialize_fn=lambda: {},
            path_override=path_override,
            remove_if_empty=True,
            remove_if_invalid=True,
        )

    @property
    def data(self) -> ContinuationConfigModel:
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
    def load(cls, path_override: str | None = None) -> "ContinuationConfig":
        """Load continuation configuration, creating with defaults if it doesn't exist.

        Args:
            path_override: Optional absolute path override for config location.

        Returns:
            ContinuationConfig instance.
        """
        return cls(path_override=path_override)

    @classmethod
    def load_if_exists(
        cls, path_override: str | None = None
    ) -> Optional["ContinuationConfig"]:
        """Load continuation configuration only if the file exists.

        Args:
            path_override: Optional absolute path override for config location.

        Returns:
            ContinuationConfig instance if file exists, None otherwise.
        """
        config = SpiffyConfig.load_if_exists(
            model_class=ContinuationConfigModel,
            locations=[(".gtcontinue", "REPO")],
            initialize_fn=lambda: {},
            path_override=path_override,
            remove_if_empty=True,
            remove_if_invalid=True,
        )
        if config is None:
            return None

        # Create a ContinuationConfig instance and inject the loaded SpiffyConfig
        instance = cls.__new__(cls)
        instance._config = config
        return instance
