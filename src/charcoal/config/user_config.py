"""User configuration management for Charcoal."""

import os
import subprocess
from typing import Any, Optional

from pydantic import BaseModel, Field

from charcoal.config.base import ConfigFactory

DEFAULT_GRAPHITE_API_SERVER = "https://api.graphite.dev/v1"
DEFAULT_GRAPHITE_APP_SERVER = "https://app.graphite.dev"


class Profile(BaseModel):
    """Alternative server profile configuration."""

    name: str
    host_prefix: str = Field(alias="hostPrefix")

    class Config:
        populate_by_name = True


class UserConfigData(BaseModel):
    """Schema for user configuration."""

    branch_prefix: Optional[str] = Field(None, alias="branchPrefix")
    branch_date: Optional[bool] = Field(None, alias="branchDate")
    branch_replacement: Optional[str] = Field(None, alias="branchReplacement")
    tips: Optional[bool] = None
    editor: Optional[str] = None
    pager: Optional[str] = None
    restack_committer_date_is_author_date: Optional[bool] = Field(
        None, alias="restackCommitterDateIsAuthorDate"
    )
    submit_include_commit_messages: Optional[bool] = Field(
        None, alias="submitIncludeCommitMessages"
    )
    connect_cli_to_local_server: Optional[bool] = Field(
        None, alias="connectCliToLocalServer"
    )
    gti_configs: Optional[list[dict[str, str]]] = Field(None, alias="gtiConfigs")
    alternative_profiles: Optional[list[Profile]] = Field(None, alias="alternativeProfiles")

    class Config:
        populate_by_name = True


class UserConfigHelpers:
    """Helper functions for user configuration."""

    def __init__(self, data: UserConfigData):
        """Initialize with config data."""
        self.data = data

    def _get_default_profile(self) -> Profile:
        """Get the default server profile."""
        profiles = self.data.alternative_profiles or []

        # Check environment variable for profile override
        if "GRAPHITE_PROFILE" in os.environ:
            profile_name = os.environ["GRAPHITE_PROFILE"]
            for p in profiles:
                if p.name == profile_name:
                    return p
            raise ValueError(f"Unknown profile {profile_name}")

        # Check for default profile
        for p in profiles:
            if p.name == "default":
                return p

        # Return built-in default
        return Profile(name="default", host_prefix="")

    def get_api_server_url(self) -> str:
        """Get the API server URL."""
        if self.data.connect_cli_to_local_server:
            # Note: In Python, we don't set NODE_TLS_REJECT_UNAUTHORIZED
            # Users should use proper certificates or environment-level config
            return "https://localhost:8000/v1"

        profile = self._get_default_profile()
        if profile.host_prefix:
            return f"https://api.{profile.host_prefix}.graphite.dev/v1"
        return DEFAULT_GRAPHITE_API_SERVER

    def get_app_server_url(self) -> str:
        """Get the app server URL."""
        profile = self._get_default_profile()
        if profile.host_prefix:
            return f"https://app.{profile.host_prefix}.graphite.dev"
        return DEFAULT_GRAPHITE_APP_SERVER

    def get_editor(self) -> str:
        """Get the configured editor command."""
        # Check environment overrides in order
        if "GT_EDITOR" in os.environ:
            return os.environ["GT_EDITOR"]

        if self.data.editor:
            return self.data.editor

        if "TEST_GT_EDITOR" in os.environ:
            return os.environ["TEST_GT_EDITOR"]

        # Try to get git's configured editor
        try:
            result = subprocess.run(
                ["git", "config", "--get", "core.editor"],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip()
        except (FileNotFoundError, OSError):
            pass

        # Fall back to environment variables
        if "GIT_EDITOR" in os.environ:
            return os.environ["GIT_EDITOR"]

        if "EDITOR" in os.environ:
            return os.environ["EDITOR"]

        # Ultimate default
        return "vi"

    def get_pager(self) -> Optional[str]:
        """Get the configured pager command."""
        # Check environment overrides in order
        if "GT_PAGER" in os.environ:
            pager = os.environ["GT_PAGER"]
        elif self.data.pager is not None:
            pager = self.data.pager
        elif "TEST_GT_PAGER" in os.environ:
            pager = os.environ["TEST_GT_PAGER"]
        else:
            # Try to get git's configured pager
            try:
                result = subprocess.run(
                    ["git", "config", "--get", "core.pager"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if result.returncode == 0 and result.stdout.strip():
                    pager = result.stdout.strip()
                elif "GIT_PAGER" in os.environ:
                    pager = os.environ["GIT_PAGER"]
                elif "PAGER" in os.environ:
                    pager = os.environ["PAGER"]
                else:
                    pager = "less"
            except (FileNotFoundError, OSError):
                pager = "less"

        # Return None for empty string, otherwise return the pager
        return None if pager == "" else pager


def create_user_config_factory() -> ConfigFactory[UserConfigData, UserConfigHelpers]:
    """Create a factory for user configuration."""
    return ConfigFactory(
        model_class=UserConfigData,
        default_locations=[
            (".graphite_user_config", "HOME"),
        ],
        initialize=lambda: {},
        helper_functions=lambda data: UserConfigHelpers(data),
        remove_if_empty=False,
        remove_if_invalid=False,
    )


# Global factory instance
user_config_factory = create_user_config_factory()
