"""User configuration for Charcoal."""

import os
import subprocess
from typing import Literal, Optional

from pydantic import BaseModel, Field

from .base import SpiffyConfig


class Profile(BaseModel):
    """Profile configuration for alternative Graphite servers."""

    name: str
    host_prefix: str = Field(alias="hostPrefix")

    model_config = {"populate_by_name": True}


class GtiConfig(BaseModel):
    """GTI configuration key-value pair."""

    key: str
    value: str


class UserConfigData(BaseModel):
    """Schema for user configuration data."""

    branch_prefix: Optional[str] = Field(None, alias="branchPrefix")
    branch_date: Optional[bool] = Field(None, alias="branchDate")
    branch_replacement: Optional[Literal["_", "-", ""]] = Field(
        None, alias="branchReplacement"
    )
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
    gti_configs: Optional[list[GtiConfig]] = Field(None, alias="gtiConfigs")
    alternative_profiles: Optional[list[Profile]] = Field(
        None, alias="alternativeProfiles"
    )

    model_config = {"populate_by_name": True}


# Constants
DEFAULT_GRAPHITE_API_SERVER = "https://api.graphite.dev/v1"
DEFAULT_GRAPHITE_APP_SERVER = "https://app.graphite.dev"


class UserConfig(SpiffyConfig[UserConfigData]):
    """User configuration manager."""

    @classmethod
    def load(
        cls,
        path_override: Optional[str] = None,
    ) -> "UserConfig":
        """
        Load user config from disk or initialize with defaults.

        Args:
            path_override: Optional absolute path override
                (or GRAPHITE_USER_CONFIG_PATH env var)

        Returns:
            A UserConfig instance
        """
        # Check for environment variable override
        env_override = os.getenv("GRAPHITE_USER_CONFIG_PATH")
        final_override = path_override or env_override

        return super().load(
            model_class=UserConfigData,
            default_locations=[(".graphite_user_config", "USER_HOME")],
            initialize=lambda: {},
            path_override=final_override,
            remove_if_empty=False,
            remove_if_invalid=False,
        )

    @classmethod
    def load_if_exists(
        cls,
        path_override: Optional[str] = None,
    ) -> Optional["UserConfig"]:
        """
        Load user config from disk only if it exists.

        Args:
            path_override: Optional absolute path override
                (or GRAPHITE_USER_CONFIG_PATH env var)

        Returns:
            A UserConfig instance if the file exists, None otherwise
        """
        # Check for environment variable override
        env_override = os.getenv("GRAPHITE_USER_CONFIG_PATH")
        final_override = path_override or env_override

        return super().load_if_exists(
            model_class=UserConfigData,
            default_locations=[(".graphite_user_config", "USER_HOME")],
            initialize=lambda: {},
            path_override=final_override,
            remove_if_empty=False,
            remove_if_invalid=False,
        )

    def get_default_profile(self) -> Profile:
        """
        Get the default profile based on GRAPHITE_PROFILE env var or config.

        Returns:
            The active profile

        Raises:
            ValueError: If the specified profile doesn't exist
        """
        alternative_profiles = self.data.alternative_profiles or []

        # Check for GRAPHITE_PROFILE environment variable
        profile_name = os.getenv("GRAPHITE_PROFILE")
        if profile_name:
            for profile in alternative_profiles:
                if profile.name == profile_name:
                    return profile
            raise ValueError(f"Unknown profile {profile_name}")

        # Look for a profile named "default"
        for profile in alternative_profiles:
            if profile.name == "default":
                return profile

        # Return the default profile
        return Profile(name="default", host_prefix="")

    def get_api_server_url(self) -> str:
        """
        Get the API server URL based on config and profile.

        Returns:
            The API server URL
        """
        if self.data.connect_cli_to_local_server:
            # Note: In production, this would also set NODE_TLS_REJECT_UNAUTHORIZED
            # but that's Node-specific. Python's httpx/requests handle this differently.
            return "https://localhost:8000/v1"

        host_prefix = self.get_default_profile().host_prefix
        if host_prefix:
            return f"https://api.{host_prefix}.graphite.dev/v1"

        return DEFAULT_GRAPHITE_API_SERVER

    def get_app_server_url(self) -> str:
        """
        Get the app server URL based on config and profile.

        Returns:
            The app server URL
        """
        host_prefix = self.get_default_profile().host_prefix
        if host_prefix:
            return f"https://app.{host_prefix}.graphite.dev"

        return DEFAULT_GRAPHITE_APP_SERVER

    def get_editor(self) -> str:
        """
        Get the editor to use, checking multiple sources in priority order.

        Priority:
        1. GT_EDITOR environment variable (single command override)
        2. User config editor setting
        3. TEST_GT_EDITOR environment variable (for tests)
        4. Git's core.editor config
        5. GIT_EDITOR environment variable
        6. EDITOR environment variable
        7. 'vi' as fallback

        Returns:
            The editor command
        """
        # GT_EDITOR - single command override
        if os.getenv("GT_EDITOR"):
            return os.getenv("GT_EDITOR")

        # User config editor
        if self.data.editor:
            return self.data.editor

        # TEST_GT_EDITOR - for tests
        if os.getenv("TEST_GT_EDITOR"):
            return os.getenv("TEST_GT_EDITOR")

        # Git's core.editor config
        git_editor = self._get_git_editor()
        if git_editor:
            return git_editor

        # GIT_EDITOR environment variable
        if os.getenv("GIT_EDITOR"):
            return os.getenv("GIT_EDITOR")

        # EDITOR environment variable
        if os.getenv("EDITOR"):
            return os.getenv("EDITOR")

        # Fallback to vi
        return "vi"

    def get_pager(self) -> Optional[str]:
        """
        Get the pager to use, checking multiple sources in priority order.

        Priority:
        1. GT_PAGER environment variable (single command override)
        2. User config pager setting
        3. TEST_GT_PAGER environment variable (for tests)
        4. Git's core.pager config
        5. GIT_PAGER environment variable
        6. PAGER environment variable
        7. 'less' as fallback

        Returns:
            The pager command, or None if pager is disabled (empty string)
        """
        pager = None

        # GT_PAGER - single command override
        if os.getenv("GT_PAGER") is not None:
            pager = os.getenv("GT_PAGER")
        # User config pager
        elif self.data.pager is not None:
            pager = self.data.pager
        # TEST_GT_PAGER - for tests
        elif os.getenv("TEST_GT_PAGER") is not None:
            pager = os.getenv("TEST_GT_PAGER")
        # Git's core.pager config
        else:
            git_pager = self._get_git_pager()
            if git_pager is not None:
                pager = git_pager
            # GIT_PAGER environment variable
            elif os.getenv("GIT_PAGER") is not None:
                pager = os.getenv("GIT_PAGER")
            # PAGER environment variable
            elif os.getenv("PAGER") is not None:
                pager = os.getenv("PAGER")
            else:
                pager = "less"

        # Empty string means no pager
        return None if pager == "" else pager

    def exec_editor(self, edit_file_path: str) -> None:
        """
        Execute the configured editor on a file.

        Args:
            edit_file_path: Path to the file to edit

        Raises:
            subprocess.CalledProcessError: If the editor command fails
        """
        editor = self.get_editor()
        command = f"{editor} {edit_file_path}"
        subprocess.run(command, shell=True, check=True)

    def _get_git_editor(self) -> Optional[str]:
        """Get the editor from git config."""
        try:
            result = subprocess.run(
                ["git", "config", "--get", "core.editor"],
                capture_output=True,
                text=True,
                check=True,
            )
            return result.stdout.strip() or None
        except (subprocess.CalledProcessError, FileNotFoundError):
            return None

    def _get_git_pager(self) -> Optional[str]:
        """Get the pager from git config."""
        try:
            result = subprocess.run(
                ["git", "config", "--get", "core.pager"],
                capture_output=True,
                text=True,
                check=True,
            )
            return result.stdout.strip() or None
        except (subprocess.CalledProcessError, FileNotFoundError):
            return None
