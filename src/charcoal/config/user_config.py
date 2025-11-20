"""User configuration management."""

import os
import subprocess
from typing import Literal, Optional

from pydantic import BaseModel, Field

from charcoal.config.base import SpiffyConfig


class GtiConfig(BaseModel):
    """GTI configuration key-value pair."""

    key: str
    value: str


class AlternativeProfile(BaseModel):
    """Alternative Graphite profile configuration."""

    name: str
    host_prefix: str = Field(alias="hostPrefix")

    class Config:
        populate_by_name = True


class UserConfigData(BaseModel):
    """User configuration data model."""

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
    host_prefix: Optional[str] = Field(default=None, alias="hostPrefix")
    gti_configs: Optional[list[GtiConfig]] = Field(default=None, alias="gtiConfigs")
    alternative_profiles: Optional[list[AlternativeProfile]] = Field(
        default=None, alias="alternativeProfiles"
    )

    class Config:
        populate_by_name = True


class UserConfig:
    """User configuration management with helper methods.

    This wraps a SpiffyConfig instance and provides convenient helper methods
    for accessing and modifying user configuration.
    """

    def __init__(self, config: SpiffyConfig[UserConfigData]):
        """Initialize UserConfig wrapper.

        Args:
            config: The underlying SpiffyConfig instance.
        """
        self._config = config

    @property
    def data(self) -> UserConfigData:
        """Get the current configuration data."""
        return self._config.data

    @property
    def path(self) -> str:
        """Get the path to the configuration file."""
        return str(self._config.path)

    def update(self, mutator):
        """Update the configuration data.

        Args:
            mutator: Function that modifies the data model.
        """
        self._config.update(mutator)

    def delete(self):
        """Delete the configuration file."""
        self._config.delete()

    def get_default_profile(self) -> AlternativeProfile:
        """Get the default profile based on GRAPHITE_PROFILE env var.

        Returns:
            The selected profile with name and host_prefix.
        """
        profile_name = os.environ.get("GRAPHITE_PROFILE", "")

        if not profile_name:
            # Default profile (no host prefix)
            return AlternativeProfile(name="", host_prefix="")

        # Look for profile in alternative_profiles
        if self.data.alternative_profiles:
            for profile in self.data.alternative_profiles:
                if profile.name == profile_name:
                    return profile

        # Profile not found
        raise ValueError(f"Unknown profile: {profile_name}")

    def get_api_server_url(self) -> str:
        """Get the API server URL based on configuration.

        Returns:
            The API server URL (e.g., "https://api.graphite.dev/v1").
        """
        if self.data.connect_cli_to_local_server:
            # Enable local development mode
            os.environ["NODE_TLS_REJECT_UNAUTHORIZED"] = "0"
            return "https://localhost:8000/v1"

        profile = self.get_default_profile()
        host_prefix = profile.host_prefix or self.data.host_prefix

        if host_prefix:
            return f"https://api.{host_prefix}.graphite.dev/v1"

        return "https://api.graphite.dev/v1"

    def get_app_server_url(self) -> str:
        """Get the app server URL based on configuration.

        Returns:
            The app server URL (e.g., "https://app.graphite.dev").
        """
        profile = self.get_default_profile()
        host_prefix = profile.host_prefix or self.data.host_prefix

        if host_prefix:
            return f"https://app.{host_prefix}.graphite.dev"

        return "https://app.graphite.dev"

    def get_editor(self) -> str:
        """Get the editor to use with cascading precedence.

        Precedence order:
        1. GT_EDITOR environment variable
        2. User config editor field
        3. TEST_GT_EDITOR environment variable (for testing)
        4. Git config core.editor
        5. EDITOR environment variable
        6. Default: 'vi'

        Returns:
            The editor command to use.
        """
        # 1. GT_EDITOR env var
        if os.environ.get("GT_EDITOR"):
            return os.environ["GT_EDITOR"]

        # 2. User config
        if self.data.editor:
            return self.data.editor

        # 3. TEST_GT_EDITOR env var (for testing)
        if os.environ.get("TEST_GT_EDITOR"):
            return os.environ["TEST_GT_EDITOR"]

        # 4. Git config
        try:
            result = subprocess.run(
                ["git", "config", "--get", "core.editor"],
                capture_output=True,
                text=True,
                check=True,
                timeout=5,
            )
            git_editor = result.stdout.strip()
            if git_editor:
                return git_editor
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
            pass

        # 5. EDITOR env var
        if os.environ.get("EDITOR"):
            return os.environ["EDITOR"]

        # 6. Default
        return "vi"

    def get_pager(self) -> Optional[str]:
        """Get the pager to use with cascading precedence.

        Precedence order:
        1. GT_PAGER environment variable
        2. User config pager field
        3. TEST_GT_PAGER environment variable (for testing)
        4. Git config core.pager
        5. PAGER environment variable
        6. Default: 'less'

        Returns:
            The pager command to use, or None if disabled.
        """
        # 1. GT_PAGER env var
        if "GT_PAGER" in os.environ:
            pager = os.environ["GT_PAGER"]
            return pager if pager else None  # Empty string means disabled

        # 2. User config
        if self.data.pager is not None:
            return self.data.pager if self.data.pager else None

        # 3. TEST_GT_PAGER env var (for testing)
        if "TEST_GT_PAGER" in os.environ:
            pager = os.environ["TEST_GT_PAGER"]
            return pager if pager else None

        # 4. Git config
        try:
            result = subprocess.run(
                ["git", "config", "--get", "core.pager"],
                capture_output=True,
                text=True,
                check=True,
                timeout=5,
            )
            git_pager = result.stdout.strip()
            if git_pager:
                return git_pager
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
            pass

        # 5. PAGER env var
        if os.environ.get("PAGER"):
            return os.environ["PAGER"]

        # 6. Default
        return "less"

    def exec_editor(self, file_path: str) -> None:
        """Execute the configured editor on a file.

        Args:
            file_path: Path to the file to edit.

        Raises:
            subprocess.CalledProcessError: If the editor command fails.
        """
        editor = self.get_editor()
        subprocess.run([editor, file_path], check=True)

    @classmethod
    def load(cls, override_path: Optional[str] = None) -> "UserConfig":
        """Load user configuration from disk or create with defaults.

        Args:
            override_path: Optional override path (e.g., from GRAPHITE_USER_CONFIG_PATH).

        Returns:
            A UserConfig instance.
        """
        # Use environment variable override if not explicitly provided
        if override_path is None:
            override_path = os.environ.get("GRAPHITE_USER_CONFIG_PATH")

        config = SpiffyConfig.load(
            model_class=UserConfigData,
            locations=[(".graphite_user_config", "USER_HOME")],
            default_factory=lambda: {},
            override_path=override_path,
            remove_if_empty=False,
            remove_if_invalid=False,
        )
        return cls(config)

    @classmethod
    def load_if_exists(cls, override_path: Optional[str] = None) -> Optional["UserConfig"]:
        """Load user configuration only if it exists.

        Args:
            override_path: Optional override path.

        Returns:
            A UserConfig instance if the file exists, None otherwise.
        """
        if override_path is None:
            override_path = os.environ.get("GRAPHITE_USER_CONFIG_PATH")

        config = SpiffyConfig.load_if_exists(
            model_class=UserConfigData,
            locations=[(".graphite_user_config", "USER_HOME")],
            default_factory=lambda: {},
            override_path=override_path,
            remove_if_empty=False,
            remove_if_invalid=False,
        )
        return cls(config) if config else None
