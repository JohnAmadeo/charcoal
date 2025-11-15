"""Continuation/state configuration for Charcoal."""

from pydantic import BaseModel, Field

from charcoal.config.base import SpiffyConfig


class ContinuationConfigData(BaseModel):
    """Continuation configuration data model.

    After Graphite is interrupted by a merge conflict, this config
    persists the state needed to resume operations:
    1. Complete the original rebase operation
    2. Sync remaining branches from remote
    3. Restack remaining branches that were queued
    """

    branches_to_sync: list[str] = Field(default_factory=list, alias="branchesToSync")
    branches_to_restack: list[str] = Field(default_factory=list, alias="branchesToRestack")
    current_branch_override: str | None = Field(default=None, alias="currentBranchOverride")
    rebased_branch_base: str | None = Field(default=None, alias="rebasedBranchBase")

    model_config = {"populate_by_name": True}


class ContinuationConfig(SpiffyConfig[ContinuationConfigData]):
    """Continuation configuration for resuming interrupted operations.

    This config is automatically removed when empty or invalid, since
    invalid state is unrecoverable and shouldn't block operations.
    """

    @classmethod
    def load(cls, override_path: str | None = None) -> "ContinuationConfig":
        """Load continuation configuration from disk or initialize with defaults.

        Args:
            override_path: Optional path override.

        Returns:
            A ContinuationConfig instance.
        """
        spf = super().load(
            model_class=ContinuationConfigData,
            initialize=lambda: {},
            default_locations=[(".gtcontinue", "REPO")],
            override_path=override_path,
            remove_if_empty=True,  # Auto-delete when empty
            remove_if_invalid=True,  # Auto-delete when invalid
        )
        return cls(
            data=spf.data,
            path=spf.path,
            model_class=ContinuationConfigData,
            remove_if_empty=True,
        )

    @classmethod
    def load_if_exists(cls, override_path: str | None = None) -> "ContinuationConfig | None":
        """Load continuation configuration only if it exists.

        Args:
            override_path: Optional path override.

        Returns:
            A ContinuationConfig instance if the file exists, None otherwise.
        """
        spf = super().load_if_exists(
            model_class=ContinuationConfigData,
            initialize=lambda: {},
            default_locations=[(".gtcontinue", "REPO")],
            override_path=override_path,
            remove_if_empty=True,
            remove_if_invalid=True,
        )
        if spf is None:
            return None
        return cls(
            data=spf.data,
            path=spf.path,
            model_class=ContinuationConfigData,
            remove_if_empty=True,
        )
