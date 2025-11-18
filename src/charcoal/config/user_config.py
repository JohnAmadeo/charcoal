"""User configuration for Charcoal."""

import os
import subprocess
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from .base import DefaultLocation, SpiffyConfig


class GtiConfig(BaseModel):
    """GTI configuration entry."""
    key: str
    value: str


class Profile(BaseModel):
    """Alternative profile for API server."""
    model_config = ConfigDict(populate_by_name=True)

    name: str
    host_prefix: str = Field(alias="hostPrefix")


class UserConfigData(BaseModel):
    """Schema for user configuration data."""
    model_config = ConfigDict(populate_by_name=True)

    branch_prefix: Optional[str] = Field(default=None, alias="branchPrefix")
    branch_date: Optional[bool] = Field(default=None, alias="branchDate")
    branch_replacement: Optional[Literal["_", "-", ""]] = Field(
        default=None, alias="branchReplacement"
    )
    tips: Optional[bool] = None
    editor: Optional[str] = None
    pager: Optional[str] = None
    restack_committer_date_is_author_date: Optional[bool] = Field(
        default=None, alias="restackCommitterDateIsAuthorDate"
    )
    submit_include_commit_messages: Optional[bool] = Field(
        default=None, alias="submitIncludeCommitMessages"
    )
    connect_cli_to_local_server: Optional[bool] = Field(
        default=None, alias="connectCliToLocalServer"
    )
    gti_configs: Optional[list[GtiConfig]] = Field(default=None, alias="gtiConfigs")
    alternative_profiles: Optional[list[Profile]] = Field(
        default=None, alias="alternativeProfiles"
    )


# Default URLs for Graphite API and App servers
DEFAULT_GRAPHITE_API_SERVER = "https://api.graphite.dev/v1"
DEFAULT_GRAPHITE_APP_SERVER = "https://app.graphite.dev"


class UserConfig(SpiffyConfig[UserConfigData]):
    """User configuration manager."""

    def __init__(self):
        """Initialize user configuration."""
        super().__init__(
            model_class=UserConfigData,
            default_locations=[
                DefaultLocation(
                    relative_path=".graphite_user_config",
                    relative_to="USER_HOME"
                )
            ],
            remove_if_empty=False,
            remove_if_invalid=False,
        )

    def get_default_profile(self) -> Profile:
        """
        Get the default profile to use.

        Checks GRAPHITE_PROFILE environment variable first,
        then looks for a profile named 'default',
        finally returns a default profile with empty host prefix.

        Returns:
            The profile to use
        """
        alternative_profiles = self.data.alternative_profiles or []

        # Check environment variable
        profile_name = os.environ.get("GRAPHITE_PROFILE")
        if profile_name:
            for profile in alternative_profiles:
                if profile.name == profile_name:
                    return profile
            raise ValueError(f"Unknown profile: {profile_name}")

        # Look for 'default' profile
        for profile in alternative_profiles:
            if profile.name == "default":
                return profile

        # Return default with empty host prefix
        return Profile(name="default", host_prefix="")

    def get_api_server_url(self) -> str:
        """
        Get the API server URL to use.

        Returns:
            API server URL
        """
        if self.data.connect_cli_to_local_server:
            # Note: In production, you may want to handle SSL verification
            # os.environ["NODE_TLS_REJECT_UNAUTHORIZED"] = "0"  # Node.js specific
            return "https://localhost:8000/v1"

        host_prefix = self.get_default_profile().host_prefix
        if host_prefix:
            return f"https://api.{host_prefix}.graphite.dev/v1"

        return DEFAULT_GRAPHITE_API_SERVER

    def get_app_server_url(self) -> str:
        """
        Get the app server URL to use.

        Returns:
            App server URL
        """
        host_prefix = self.get_default_profile().host_prefix
        if host_prefix:
            return f"https://app.{host_prefix}.graphite.dev"

        return DEFAULT_GRAPHITE_APP_SERVER

    def get_editor(self) -> str:
        """
        Get the editor to use.

        Checks in order:
        1. GT_EDITOR environment variable (single command override)
        2. User config editor setting
        3. TEST_GT_EDITOR environment variable (for tests)
        4. Git's core.editor config
        5. GIT_EDITOR environment variable
        6. EDITOR environment variable
        7. 'vi' as fallback

        Returns:
            Editor command
        """
        # Check environment override
        if "GT_EDITOR" in os.environ:
            return os.environ["GT_EDITOR"]

        # Check user config
        if self.data.editor:
            return self.data.editor

        # Check test override
        if "TEST_GT_EDITOR" in os.environ:
            return os.environ["TEST_GT_EDITOR"]

        # Try to get git's editor
        git_editor = self._get_git_editor()
        if git_editor:
            return git_editor

        # Check GIT_EDITOR
        if "GIT_EDITOR" in os.environ:
            return os.environ["GIT_EDITOR"]

        # Check EDITOR
        if "EDITOR" in os.environ:
            return os.environ["EDITOR"]

        # Fallback to vi
        return "vi"

    def get_pager(self) -> Optional[str]:
        """
        Get the pager to use.

        Checks in order:
        1. GT_PAGER environment variable (single command override)
        2. User config pager setting
        3. TEST_GT_PAGER environment variable (for tests)
        4. Git's core.pager config
        5. GIT_PAGER environment variable
        6. PAGER environment variable
        7. 'less' as fallback

        Returns:
            Pager command, or None if empty string is configured
        """
        # Check environment override
        if "GT_PAGER" in os.environ:
            pager = os.environ["GT_PAGER"]
            return None if pager == "" else pager

        # Check user config
        if self.data.pager is not None:
            return None if self.data.pager == "" else self.data.pager

        # Check test override
        if "TEST_GT_PAGER" in os.environ:
            pager = os.environ["TEST_GT_PAGER"]
            return None if pager == "" else pager

        # Try to get git's pager
        git_pager = self._get_git_pager()
        if git_pager:
            return None if git_pager == "" else git_pager

        # Check GIT_PAGER
        if "GIT_PAGER" in os.environ:
            pager = os.environ["GIT_PAGER"]
            return None if pager == "" else pager

        # Check PAGER
        if "PAGER" in os.environ:
            pager = os.environ["PAGER"]
            return None if pager == "" else pager

        # Fallback to less
        return "less"

    def exec_editor(self, edit_file_path: str) -> None:
        """
        Execute the configured editor on a file.

        Args:
            edit_file_path: Path to the file to edit

        Raises:
            subprocess.CalledProcessError: If editor command fails
        """
        editor = self.get_editor()
        command = f"{editor} {edit_file_path}"

        subprocess.run(
            command,
            shell=True,
            check=True,
            encoding="utf-8"
        )

    def _get_git_editor(self) -> Optional[str]:
        """
        Get the editor from git config.

        Returns:
            Git's configured editor, or None if not set
        """
        try:
            result = subprocess.run(
                ["git", "config", "--get", "core.editor"],
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout.strip() or None
        except (subprocess.CalledProcessError, FileNotFoundError):
            return None

    def _get_git_pager(self) -> Optional[str]:
        """
        Get the pager from git config.

        Returns:
            Git's configured pager, or None if not set
        """
        try:
            result = subprocess.run(
                ["git", "config", "--get", "core.pager"],
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout.strip() or None
        except (subprocess.CalledProcessError, FileNotFoundError):
            return None


def load_user_config(path_override: Optional[str] = None) -> UserConfig:
    """
    Load the user configuration.

    Args:
        path_override: Optional path override

    Returns:
        Loaded UserConfig instance
    """
    config = UserConfig()
    config.load(path_override)
    return config


def load_user_config_if_exists(path_override: Optional[str] = None) -> Optional[UserConfig]:
    """
    Load the user configuration if it exists.

    Args:
        path_override: Optional path override

    Returns:
        Loaded UserConfig instance, or None if file doesn't exist
    """
    config = UserConfig()
    return config.load_if_exists(path_override)
