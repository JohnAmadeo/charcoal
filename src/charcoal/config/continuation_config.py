"""Continuation/state configuration for Charcoal.

After Graphite is interrupted by a merge conflict, upon continuing, there
are 3 main things we need to do, in the following order:

1) Complete the original rebase operation.
2) Sync any remaining branches from remote.
3) Restack any remaining branches that were queued.

This configuration persists the queue of branches to be restacked.
We also store the Graphite current branch, so that we can switch back to it.
We need to keep track of the new parentBranchRevision for the branch that
hit a merge conflict, as we cannot pull this information from Git.
"""

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from .base import DefaultLocation, SpiffyConfig


class ContinuationConfigData(BaseModel):
    """Schema for continuation configuration data."""
    model_config = ConfigDict(populate_by_name=True)

    branches_to_sync: list[str] = Field(default_factory=list, alias="branchesToSync")
    branches_to_restack: list[str] = Field(
        default_factory=list, alias="branchesToRestack"
    )
    current_branch_override: Optional[str] = Field(
        default=None, alias="currentBranchOverride"
    )
    rebased_branch_base: Optional[str] = Field(default=None, alias="rebasedBranchBase")


class ContinuationConfig(SpiffyConfig[ContinuationConfigData]):
    """Continuation/state configuration manager."""

    def __init__(self):
        """Initialize continuation configuration."""
        super().__init__(
            model_class=ContinuationConfigData,
            default_locations=[
                DefaultLocation(
                    relative_path=".gtcontinue",
                    relative_to="REPO"
                )
            ],
            remove_if_empty=True,
            remove_if_invalid=True,
        )


def load_continuation_config(path_override: Optional[str] = None) -> ContinuationConfig:
    """
    Load the continuation configuration.

    Args:
        path_override: Optional path override

    Returns:
        Loaded ContinuationConfig instance
    """
    config = ContinuationConfig()
    config.load(path_override)
    return config


def load_continuation_config_if_exists(
    path_override: Optional[str] = None
) -> Optional[ContinuationConfig]:
    """
    Load the continuation configuration if it exists.

    Args:
        path_override: Optional path override

    Returns:
        Loaded ContinuationConfig instance, or None if file doesn't exist
    """
    config = ContinuationConfig()
    return config.load_if_exists(path_override)
