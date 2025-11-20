"""Continuation state configuration for Charcoal."""

from typing import Optional

from pydantic import BaseModel, Field

from .base import SpiffyConfig


class ContinuationConfigData(BaseModel):
    """
    Schema for continuation configuration data.

    After Graphite is interrupted by a merge conflict, upon continuing, there
    are 3 main things we need to do, in the following order:

    1) Complete the original rebase operation.
    2) Sync any remaining branches from remote.
    3) Restack any remaining branches that were queued.

    This object persists the queue of branches to be restacked.
    We also store the Graphite current branch, so that we can switch back to it.
    We need to keep track of the new parentBranchRevision for the branch that
    hit a merge conflict, as we cannot pull this information from Git.
    """

    branches_to_sync: list[str] = Field(default_factory=list, alias="branchesToSync")
    branches_to_restack: list[str] = Field(
        default_factory=list, alias="branchesToRestack"
    )
    current_branch_override: Optional[str] = Field(None, alias="currentBranchOverride")
    rebased_branch_base: Optional[str] = Field(None, alias="rebasedBranchBase")

    model_config = {"populate_by_name": True}


class ContinuationConfig(SpiffyConfig[ContinuationConfigData]):
    """Continuation state configuration manager."""

    @classmethod
    def load(
        cls,
        path_override: Optional[str] = None,
    ) -> "ContinuationConfig":
        """
        Load continuation config from disk or initialize with defaults.

        Args:
            path_override: Optional absolute path override

        Returns:
            A ContinuationConfig instance
        """
        return super().load(
            model_class=ContinuationConfigData,
            default_locations=[(".gtcontinue", "REPO")],
            initialize=lambda: {},
            path_override=path_override,
            remove_if_empty=True,
            remove_if_invalid=True,
        )

    @classmethod
    def load_if_exists(
        cls,
        path_override: Optional[str] = None,
    ) -> Optional["ContinuationConfig"]:
        """
        Load continuation config from disk only if it exists.

        Args:
            path_override: Optional absolute path override

        Returns:
            A ContinuationConfig instance if the file exists, None otherwise
        """
        return super().load_if_exists(
            model_class=ContinuationConfigData,
            default_locations=[(".gtcontinue", "REPO")],
            initialize=lambda: {},
            path_override=path_override,
            remove_if_empty=True,
            remove_if_invalid=True,
        )
