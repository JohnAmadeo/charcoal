"""Continuation/state configuration management for Charcoal."""

from typing import Optional

from pydantic import BaseModel, Field

from charcoal.config.base import ConfigFactory


class ContinuationConfigData(BaseModel):
    """Schema for continuation configuration."""

    branches_to_sync: list[str] = Field(default_factory=list, alias="branchesToSync")
    branches_to_restack: list[str] = Field(default_factory=list, alias="branchesToRestack")
    current_branch_override: Optional[str] = Field(None, alias="currentBranchOverride")
    rebased_branch_base: Optional[str] = Field(None, alias="rebasedBranchBase")

    class Config:
        populate_by_name = True


class ContinuationConfigHelpers:
    """Helper functions for continuation configuration."""

    def __init__(self, data: ContinuationConfigData):
        """Initialize with config data."""
        self.data = data


def create_continuation_config_factory() -> ConfigFactory[ContinuationConfigData, ContinuationConfigHelpers]:
    """Create a factory for continuation configuration."""
    return ConfigFactory(
        model_class=ContinuationConfigData,
        default_locations=[
            (".gtcontinue", "REPO"),
        ],
        initialize=lambda: {},
        helper_functions=lambda data: ContinuationConfigHelpers(data),
        remove_if_empty=True,
        remove_if_invalid=True,
    )


# Global factory instance
continuation_config_factory = create_continuation_config_factory()
