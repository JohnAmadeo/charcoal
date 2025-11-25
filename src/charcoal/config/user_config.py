"""User configuration for Charcoal."""

import os
import subprocess
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from .base import SpiffyConfig

# Default server URLs
DEFAULT_GRAPHITE_API_SERVER = "https://api.graphite.dev/v1"
DEFAULT_GRAPHITE_APP_SERVER = "https://app.graphite.dev"


class Profile(BaseModel):
    """Alternative profile configuration for multi-environment support."""

    model_config = ConfigDict(populate_by_name=True)

    name: str
    host_prefix: str = Field(..., alias="hostPrefix")


class GTIConfig(BaseModel):
    """Git Tree Interface configuration."""

    key: str
    value: str


class UserConfigModel(BaseModel):
    """Schema for user configuration file (~/.graphite_user_config).

    This configuration stores user preferences that apply across all repositories.
    """

    model_config = ConfigDict(populate_by_name=True)

    branch_prefix: str | None = Field(None, alias="branchPrefix")
    branch_date: bool | None = Field(None, alias="branchDate")
    branch_replacement: Literal["_", "-", ""] | None = Field(
        None, alias="branchReplacement"
    )
    tips: bool | None = None
    editor: str | None = None
    pager: str | None = None
    restack_committer_date_is_author_date: bool | None = Field(
        None, alias="restackCommitterDateIsAuthorDate"
    )
    submit_include_commit_messages: bool | None = Field(
        None, alias="submitIncludeCommitMessages"
    )
    connect_cli_to_local_server: bool | None = Field(
        None, alias="connectCliToLocalServer"
    )
    gti_configs: list[GTIConfig] | None = Field(None, alias="gtiConfigs")
    alternative_profiles: list[Profile] | None = Field(
        None, alias="alternativeProfiles"
    )


class UserConfig:
    """User configuration manager with helper methods.

    This class wraps SpiffyConfig and provides convenient methods for accessing
    user configuration values with proper fallback logic.
    """

    def __init__(self, path_override: str | None = None):
        """Initialize user configuration.

        Args:
            path_override: Optional absolute path override for config location.
        """
        self._config = SpiffyConfig.load(
            model_class=UserConfigModel,
            locations=[(".graphite_user_config", "USER_HOME")],
            initialize_fn=lambda: {},
            path_override=path_override,
            remove_if_empty=False,
            remove_if_invalid=False,
        )

    @property
    def data(self) -> UserConfigModel:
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

    def get_default_profile(self) -> Profile:
        """Get the active profile based on GRAPHITE_PROFILE env var.

        Returns:
            The active profile configuration.

        Raises:
            ValueError: If GRAPHITE_PROFILE specifies an unknown profile.
        """
        alternative_profiles = self.data.alternative_profiles or []

        # Check for environment variable override
        profile_name = os.environ.get("GRAPHITE_PROFILE")
        if profile_name:
            for profile in alternative_profiles:
                if profile.name == profile_name:
                    return profile
            raise ValueError(f"Unknown profile: {profile_name}")

        # Look for a profile named 'default'
        for profile in alternative_profiles:
            if profile.name == "default":
                return profile

        # Return the default profile with empty host prefix
        return Profile(name="default", hostPrefix="")

    def get_api_server_url(self) -> str:
        """Get the API server URL with profile and local server support.

        Returns:
            The API server URL to use.
        """
        if self.data.connect_cli_to_local_server:
            # Note: In Python, we don't set NODE_TLS_REJECT_UNAUTHORIZED
            # SSL verification should be handled by the HTTP client (httpx)
            return "https://localhost:8000/v1"

        host_prefix = self.get_default_profile().host_prefix
        if host_prefix:
            return f"https://api.{host_prefix}.graphite.dev/v1"

        return DEFAULT_GRAPHITE_API_SERVER

    def get_app_server_url(self) -> str:
        """Get the application server URL with profile support.

        Returns:
            The app server URL to use.
        """
        host_prefix = self.get_default_profile().host_prefix
        if host_prefix:
            return f"https://app.{host_prefix}.graphite.dev"

        return DEFAULT_GRAPHITE_APP_SERVER

    def get_editor(self) -> str:
        """Get the editor command with proper fallback logic.

        Priority order:
        1. GT_EDITOR environment variable (single command override)
        2. User config editor field
        3. TEST_GT_EDITOR environment variable (for tests)
        4. Git config core.editor
        5. GIT_EDITOR environment variable
        6. EDITOR environment variable
        7. 'vi' as final fallback

        Returns:
            The editor command to use.
        """
        # Check environment overrides first
        if "GT_EDITOR" in os.environ:
            return os.environ["GT_EDITOR"]

        # Check user config
        if self.data.editor:
            return self.data.editor

        # Check test override
        if "TEST_GT_EDITOR" in os.environ:
            return os.environ["TEST_GT_EDITOR"]

        # Try to get git's configured editor
        git_editor = self._get_git_editor()
        if git_editor:
            return git_editor

        # Check standard environment variables
        if "GIT_EDITOR" in os.environ:
            return os.environ["GIT_EDITOR"]

        if "EDITOR" in os.environ:
            return os.environ["EDITOR"]

        # Final fallback
        return "vi"

    def get_pager(self) -> str | None:
        """Get the pager command with proper fallback logic.

        Priority order:
        1. GT_PAGER environment variable (single command override)
        2. User config pager field
        3. TEST_GT_PAGER environment variable (for tests)
        4. Git config core.pager
        5. GIT_PAGER environment variable
        6. PAGER environment variable
        7. 'less' as final fallback

        Returns:
            The pager command to use, or None if pager is explicitly disabled.
        """
        # Check environment overrides first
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

        # Try to get git's configured pager
        git_pager = self._get_git_pager()
        if git_pager is not None:
            return git_pager

        # Check standard environment variables
        if "GIT_PAGER" in os.environ:
            pager = os.environ["GIT_PAGER"]
            return None if pager == "" else pager

        if "PAGER" in os.environ:
            pager = os.environ["PAGER"]
            return None if pager == "" else pager

        # Final fallback
        return "less"

    def _get_git_editor(self) -> str | None:
        """Get the editor from git config.

        Returns:
            Git's configured editor, or None if not configured.
        """
        try:
            result = subprocess.run(
                ["git", "config", "--get", "core.editor"],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode == 0:
                editor = result.stdout.strip()
                return editor if editor else None
        except (subprocess.SubprocessError, FileNotFoundError):
            pass
        return None

    def _get_git_pager(self) -> str | None:
        """Get the pager from git config.

        Returns:
            Git's configured pager, or None if not configured or explicitly disabled.
        """
        try:
            result = subprocess.run(
                ["git", "config", "--get", "core.pager"],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode == 0:
                pager = result.stdout.strip()
                return None if pager == "" else pager
        except (subprocess.SubprocessError, FileNotFoundError):
            pass
        return None

    @classmethod
    def load(cls, path_override: str | None = None) -> "UserConfig":
        """Load user configuration, creating with defaults if it doesn't exist.

        Args:
            path_override: Optional absolute path override for config location.

        Returns:
            UserConfig instance.
        """
        return cls(path_override=path_override)

    @classmethod
    def load_if_exists(cls, path_override: str | None = None) -> Optional["UserConfig"]:
        """Load user configuration only if the file exists.

        Args:
            path_override: Optional absolute path override for config location.

        Returns:
            UserConfig instance if file exists, None otherwise.
        """
        config = SpiffyConfig.load_if_exists(
            model_class=UserConfigModel,
            locations=[(".graphite_user_config", "USER_HOME")],
            initialize_fn=lambda: {},
            path_override=path_override,
            remove_if_empty=False,
            remove_if_invalid=False,
        )
        if config is None:
            return None

        # Create a UserConfig instance and inject the loaded SpiffyConfig
        instance = cls.__new__(cls)
        instance._config = config
        return instance
