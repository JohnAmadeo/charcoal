"""User configuration for Charcoal."""

import os
import subprocess
from typing import Literal

from pydantic import BaseModel, Field

from charcoal.config.base import SpiffyConfig


class AlternativeProfile(BaseModel):
    """Alternative Graphite profile configuration."""

    name: str
    host_prefix: str = Field(alias="hostPrefix")

    model_config = {"populate_by_name": True}


class GTIConfig(BaseModel):
    """Custom GTI configuration."""

    key: str
    value: str


class UserConfigData(BaseModel):
    """User configuration data model."""

    branch_prefix: str | None = Field(default=None, alias="branchPrefix")
    branch_date: bool | None = Field(default=None, alias="branchDate")
    branch_replacement: Literal["_", "-", ""] | None = Field(
        default=None, alias="branchReplacement"
    )
    tips: bool | None = None
    editor: str | None = None
    pager: str | None = None
    restack_committer_date_is_author_date: bool | None = Field(
        default=None, alias="restackCommitterDateIsAuthorDate"
    )
    submit_include_commit_messages: bool | None = Field(
        default=None, alias="submitIncludeCommitMessages"
    )
    connect_cli_to_local_server: bool | None = Field(
        default=None, alias="connectCliToLocalServer"
    )
    gti_configs: list[GTIConfig] | None = Field(default=None, alias="gtiConfigs")
    alternative_profiles: list[AlternativeProfile] | None = Field(
        default=None, alias="alternativeProfiles"
    )

    model_config = {"populate_by_name": True}


class UserConfig(SpiffyConfig[UserConfigData]):
    """User configuration with helper methods."""

    DEFAULT_GRAPHITE_API_SERVER = "https://api.graphite.dev/v1"
    DEFAULT_GRAPHITE_APP_SERVER = "https://app.graphite.dev"

    def _get_default_profile(self) -> AlternativeProfile:
        """Get the default profile based on environment and config.

        Priority:
        1. GRAPHITE_PROFILE environment variable
        2. Named 'default' profile in config
        3. Built-in default (empty host prefix)

        Returns:
            The selected profile.

        Raises:
            ValueError: If GRAPHITE_PROFILE references an unknown profile.
        """
        alternative_profiles = self.data.alternative_profiles or []

        # Priority 1: GRAPHITE_PROFILE environment variable
        profile_name = os.environ.get("GRAPHITE_PROFILE")
        if profile_name:
            for profile in alternative_profiles:
                if profile.name == profile_name:
                    return profile
            raise ValueError(f"Unknown profile: {profile_name}")

        # Priority 2: Named 'default' profile in config
        for profile in alternative_profiles:
            if profile.name == "default":
                return profile

        # Priority 3: Built-in default
        return AlternativeProfile(name="default", host_prefix="")

    def get_api_server_url(self) -> str:
        """Get the API server URL.

        Respects the connectCliToLocalServer setting and alternative profiles.

        Returns:
            The API server URL.
        """
        if self.data.connect_cli_to_local_server:
            # Note: In production, you might want to set NODE_TLS_REJECT_UNAUTHORIZED=0
            # but that's environment-specific
            return "https://localhost:8000/v1"

        host_prefix = self._get_default_profile().host_prefix
        if host_prefix:
            return f"https://api.{host_prefix}.graphite.dev/v1"

        return self.DEFAULT_GRAPHITE_API_SERVER

    def get_app_server_url(self) -> str:
        """Get the app server URL.

        Returns:
            The app server URL.
        """
        host_prefix = self._get_default_profile().host_prefix
        if host_prefix:
            return f"https://app.{host_prefix}.graphite.dev"

        return self.DEFAULT_GRAPHITE_APP_SERVER

    def get_editor(self) -> str:
        """Get the editor to use.

        Priority order:
        1. GT_EDITOR environment variable
        2. User config editor setting
        3. TEST_GT_EDITOR environment variable (for testing)
        4. Git config core.editor
        5. GIT_EDITOR environment variable
        6. EDITOR environment variable
        7. 'vi' as fallback

        Returns:
            The editor command.
        """
        # Check environment variables first
        if editor := os.environ.get("GT_EDITOR"):
            return editor

        # Check user config
        if self.data.editor:
            return self.data.editor

        # Test override
        if editor := os.environ.get("TEST_GT_EDITOR"):
            return editor

        # Try git config
        if editor := self._get_git_config("core.editor"):
            return editor

        # Fall back to environment variables
        if editor := os.environ.get("GIT_EDITOR"):
            return editor

        if editor := os.environ.get("EDITOR"):
            return editor

        # Final fallback
        return "vi"

    def get_pager(self) -> str | None:
        """Get the pager to use.

        Priority order:
        1. GT_PAGER environment variable
        2. User config pager setting
        3. TEST_GT_PAGER environment variable (for testing)
        4. Git config core.pager
        5. GIT_PAGER environment variable
        6. PAGER environment variable
        7. 'less' as fallback

        Returns:
            The pager command, or None if explicitly set to empty string.
        """
        # Check environment variables first (check existence, not truthiness)
        if "GT_PAGER" in os.environ:
            pager = os.environ["GT_PAGER"]
            return None if pager == "" else pager

        # Check user config
        if self.data.pager is not None:
            return None if self.data.pager == "" else self.data.pager

        # Test override
        if "TEST_GT_PAGER" in os.environ:
            pager = os.environ["TEST_GT_PAGER"]
            return None if pager == "" else pager

        # Try git config
        if pager := self._get_git_config("core.pager"):
            return None if pager == "" else pager

        # Fall back to environment variables
        if "GIT_PAGER" in os.environ:
            pager = os.environ["GIT_PAGER"]
            return None if pager == "" else pager

        if "PAGER" in os.environ:
            pager = os.environ["PAGER"]
            return None if pager == "" else pager

        # Final fallback
        return "less"

    def exec_editor(self, edit_file_path: str) -> None:
        """Execute the configured editor on a file.

        Args:
            edit_file_path: Path to the file to edit.

        Raises:
            subprocess.CalledProcessError: If the editor command fails.
        """
        editor = self.get_editor()
        command = f"{editor} {edit_file_path}"

        try:
            subprocess.run(command, shell=True, check=True)
        except subprocess.CalledProcessError as e:
            raise subprocess.CalledProcessError(
                e.returncode,
                command,
                e.output,
                e.stderr,
            ) from e

    @staticmethod
    def _get_git_config(key: str) -> str | None:
        """Get a value from git config.

        Args:
            key: The git config key (e.g., 'core.editor').

        Returns:
            The config value, or None if not set.
        """
        try:
            result = subprocess.run(
                ["git", "config", "--get", key],
                capture_output=True,
                text=True,
                check=True,
            )
            return result.stdout.strip() or None
        except (subprocess.CalledProcessError, FileNotFoundError):
            return None

    @classmethod
    def load(cls, override_path: str | None = None) -> "UserConfig":
        """Load user configuration from disk or initialize with defaults.

        Args:
            override_path: Optional path override (from GRAPHITE_USER_CONFIG_PATH).

        Returns:
            A UserConfig instance.
        """
        spf = super().load(
            model_class=UserConfigData,
            initialize=lambda: {},
            default_locations=[(".graphite_user_config", "USER_HOME")],
            override_path=override_path,
            remove_if_empty=False,
            remove_if_invalid=False,
        )
        return cls(
            data=spf.data,
            path=spf.path,
            model_class=UserConfigData,
            remove_if_empty=False,
        )

    @classmethod
    def load_if_exists(cls, override_path: str | None = None) -> "UserConfig | None":
        """Load user configuration only if it exists.

        Args:
            override_path: Optional path override.

        Returns:
            A UserConfig instance if the file exists, None otherwise.
        """
        spf = super().load_if_exists(
            model_class=UserConfigData,
            initialize=lambda: {},
            default_locations=[(".graphite_user_config", "USER_HOME")],
            override_path=override_path,
            remove_if_empty=False,
            remove_if_invalid=False,
        )
        if spf is None:
            return None
        return cls(
            data=spf.data,
            path=spf.path,
            model_class=UserConfigData,
            remove_if_empty=False,
        )
