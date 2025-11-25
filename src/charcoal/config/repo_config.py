"""Repository configuration for Charcoal."""

import re
import subprocess
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from .base import SpiffyConfig


class RepoConfigModel(BaseModel):
    """Schema for repository configuration file (.git/.graphite_repo_config).

    This configuration stores repository-specific settings.
    """

    model_config = ConfigDict(populate_by_name=True)

    host: str | None = None
    owner: str | None = None
    name: str | None = None
    trunk: str | None = None
    remote: str | None = None
    last_fetched_pr_info_ms: int | None = Field(None, alias="lastFetchedPRInfoMs")
    is_github_integration_enabled: bool | None = Field(
        None, alias="isGithubIntegrationEnabled"
    )


class RepoInfo:
    """Parsed repository information from remote URL."""

    def __init__(self, host: str, owner: str, name: str):
        self.host = host
        self.owner = owner
        self.name = name


class RepoConfig:
    """Repository configuration manager with helper methods.

    This class wraps SpiffyConfig and provides convenient methods for accessing
    repository configuration with inference from git remote URLs.
    """

    def __init__(self, path_override: str | None = None):
        """Initialize repository configuration.

        Args:
            path_override: Optional absolute path override for config location.
        """
        self._config = SpiffyConfig.load(
            model_class=RepoConfigModel,
            locations=[(".graphite_repo_config", "REPO")],
            initialize_fn=lambda: {},
            path_override=path_override,
            remove_if_empty=False,
            remove_if_invalid=False,
        )

    @property
    def data(self) -> RepoConfigModel:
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

    def set_remote(self, remote: str) -> None:
        """Set the remote name.

        Args:
            remote: The git remote name (e.g., 'origin').
        """
        self.update(lambda data: setattr(data, "remote", remote))

    def get_remote(self) -> str:
        """Get the remote name with fallback to 'origin'.

        Returns:
            The git remote name to use.
        """
        return self.data.remote or "origin"

    def set_trunk(self, trunk: str) -> None:
        """Set the trunk branch name.

        Args:
            trunk: The trunk branch name (e.g., 'main' or 'master').
        """
        self.update(lambda data: setattr(data, "trunk", trunk))

    def set_is_github_integration_enabled(self, is_enabled: bool) -> None:
        """Set whether GitHub integration is enabled.

        Args:
            is_enabled: True to enable GitHub integration, False to disable.
        """
        self.update(
            lambda data: setattr(data, "is_github_integration_enabled", is_enabled)
        )

    def get_is_github_integration_enabled(self) -> bool:
        """Check if GitHub integration is enabled.

        Returns:
            True if GitHub integration is enabled (default), False otherwise.
        """
        return (
            self.data.is_github_integration_enabled
            if self.data.is_github_integration_enabled is not None
            else True
        )

    def graphite_initialized(self) -> bool:
        """Check if Graphite has been initialized in this repository.

        Returns:
            True if trunk branch is configured, False otherwise.
        """
        return self.data.trunk is not None

    def get_repo_host(self) -> str:
        """Get the repository host (e.g., 'github.com').

        Returns:
            The repository host.

        Raises:
            ValueError: If host cannot be determined from config or remote.
        """
        if self.data.host:
            return self.data.host

        inferred = self._infer_repo_info()
        if inferred:
            return inferred.host

        raise ValueError(
            "Could not determine the host of this repo (e.g. 'github.com'). "
            "Please manually set the repo host in configuration."
        )

    def get_repo_owner(self) -> str:
        """Get the repository owner (e.g., 'danerwilliams').

        Returns:
            The repository owner.

        Raises:
            ValueError: If owner cannot be determined from config or remote.
        """
        if self.data.owner:
            return self.data.owner

        inferred = self._infer_repo_info()
        if inferred:
            return inferred.owner

        raise ValueError(
            "Could not determine the owner of this repo. "
            "Please manually set the repo owner in configuration."
        )

    def get_repo_name(self) -> str:
        """Get the repository name (e.g., 'charcoal').

        Returns:
            The repository name.

        Raises:
            ValueError: If name cannot be determined from config or remote.
        """
        if self.data.name:
            return self.data.name

        inferred = self._infer_repo_info()
        if inferred:
            return inferred.name

        raise ValueError(
            "Could not determine the name of this repo. "
            "Please manually set the repo name in configuration."
        )

    def _infer_repo_info(self) -> RepoInfo | None:
        """Infer repository information from git remote URL.

        Returns:
            RepoInfo if inference succeeds, None otherwise.

        Raises:
            ValueError: If git command fails or URL cannot be parsed.
        """
        remote = self.get_remote()

        try:
            result = subprocess.run(
                ["git", "config", "--get", f"remote.{remote}.url"],
                capture_output=True,
                text=True,
                check=False,
            )

            if result.returncode != 0 or not result.stdout.strip():
                raise ValueError(
                    f"Failed to get URL for remote '{remote}'. "
                    f"Please ensure the remote exists."
                )

            url = result.stdout.strip()
            parsed = self._parse_repo_url(url)

            if not parsed:
                raise ValueError(
                    f"Failed to parse repository information from remote URL: {url}. "
                    f"Please manually set the repo owner and name in configuration."
                )

            return parsed

        except (subprocess.SubprocessError, FileNotFoundError) as e:
            raise ValueError(
                f"Failed to run git command to infer repo info: {str(e)}"
            ) from e

    @staticmethod
    def _parse_repo_url(url: str) -> RepoInfo | None:
        """Parse repository info from a git remote URL.

        Supports various URL formats:
        - https://github.com/owner/repo
        - https://github.com/owner/repo.git
        - github.com:owner/repo.git
        - git@github.com:owner/repo.git
        - ssh:git@github.com:owner/repo.git
        - ssh://git@github.com/owner/repo.git
        - git+ssh:git@github.com:owner/repo.git

        Args:
            url: The git remote URL to parse.

        Returns:
            RepoInfo if parsing succeeds, None otherwise.
        """
        # Regex pattern to match various git URL formats
        # Group 1: hostname from https URLs
        # Group 2: hostname from ssh/git URLs
        # Group 3: owner
        # Group 4: repo name
        pattern = r"(?:https://(.*)\/|(?:git\+ssh://|ssh://)?(?:git@)?([^:/]*)[:/])([^/]+)/(.+?)(?:\.git)?$"

        match = re.match(pattern, url)
        if not match:
            return None

        hostname1, hostname2, owner, repo = match.groups()
        hostname = hostname1 or hostname2

        return RepoInfo(host=hostname, owner=owner, name=repo)

    @classmethod
    def load(cls, path_override: str | None = None) -> "RepoConfig":
        """Load repository configuration, creating with defaults if it doesn't exist.

        Args:
            path_override: Optional absolute path override for config location.

        Returns:
            RepoConfig instance.
        """
        return cls(path_override=path_override)

    @classmethod
    def load_if_exists(
        cls, path_override: str | None = None
    ) -> Optional["RepoConfig"]:
        """Load repository configuration only if the file exists.

        Args:
            path_override: Optional absolute path override for config location.

        Returns:
            RepoConfig instance if file exists, None otherwise.
        """
        config = SpiffyConfig.load_if_exists(
            model_class=RepoConfigModel,
            locations=[(".graphite_repo_config", "REPO")],
            initialize_fn=lambda: {},
            path_override=path_override,
            remove_if_empty=False,
            remove_if_invalid=False,
        )
        if config is None:
            return None

        # Create a RepoConfig instance and inject the loaded SpiffyConfig
        instance = cls.__new__(cls)
        instance._config = config
        return instance
