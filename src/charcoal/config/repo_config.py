"""Repository configuration management."""

import re
import subprocess
from typing import Optional

from pydantic import BaseModel, Field

from charcoal.config.base import ConfigError, SpiffyConfig


class RepoConfigData(BaseModel):
    """Repository configuration data model."""

    host: Optional[str] = None
    owner: Optional[str] = None
    name: Optional[str] = None
    trunk: Optional[str] = None
    remote: Optional[str] = None
    last_fetched_pr_info_ms: Optional[int] = Field(default=None, alias="lastFetchedPRInfoMs")
    is_github_integration_enabled: Optional[bool] = Field(
        default=None, alias="isGithubIntegrationEnabled"
    )

    class Config:
        populate_by_name = True


class GitHubInfo(BaseModel):
    """Inferred GitHub repository information."""

    repo_host: str
    repo_owner: str
    repo_name: str


class RepoConfig:
    """Repository configuration management with helper methods.

    This wraps a SpiffyConfig instance and provides convenient helper methods
    for accessing and modifying repository configuration.
    """

    # Regex for parsing GitHub URLs
    # Matches: https://host/owner/repo, git@host:owner/repo, ssh://git@host/owner/repo, etc.
    GITHUB_URL_REGEX = re.compile(
        r"(?:https://(.*)/"
        r"|(?:git\+ssh://|ssh://)?(?:git@)?([^:/]*)[:/])"
        r"([^/]+)/(.+?)(?:\.git)?$"
    )

    def __init__(self, config: SpiffyConfig[RepoConfigData]):
        """Initialize RepoConfig wrapper.

        Args:
            config: The underlying SpiffyConfig instance.
        """
        self._config = config

    @property
    def data(self) -> RepoConfigData:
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

    def get_remote(self) -> str:
        """Get the git remote name.

        Returns:
            The remote name (defaults to 'origin').
        """
        return self.data.remote or "origin"

    def set_remote(self, remote: str) -> None:
        """Set the git remote name.

        Args:
            remote: The remote name to set.
        """
        self.update(lambda data: setattr(data, "remote", remote))

    def set_trunk(self, trunk: str) -> None:
        """Set the trunk branch name.

        Args:
            trunk: The trunk branch name to set.
        """
        self.update(lambda data: setattr(data, "trunk", trunk))

    def set_is_github_integration_enabled(self, is_enabled: bool) -> None:
        """Set whether GitHub integration is enabled.

        Args:
            is_enabled: Whether to enable GitHub integration.
        """
        self.update(lambda data: setattr(data, "is_github_integration_enabled", is_enabled))

    def get_is_github_integration_enabled(self) -> bool:
        """Get whether GitHub integration is enabled.

        Returns:
            True if enabled (default), False otherwise.
        """
        enabled = self.data.is_github_integration_enabled
        return enabled if enabled is not None else True

    def graphite_initialized(self) -> bool:
        """Check if Graphite has been initialized for this repo.

        Returns:
            True if the trunk branch has been set.
        """
        return self.data.trunk is not None

    def _infer_repo_github_info(self, remote: str) -> Optional[GitHubInfo]:
        """Infer GitHub repository information from git remote URL.

        Args:
            remote: The git remote name (e.g., 'origin').

        Returns:
            GitHubInfo if successfully inferred, None otherwise.
        """
        try:
            # Get the remote URL
            result = subprocess.run(
                ["git", "remote", "get-url", remote],
                capture_output=True,
                text=True,
                check=True,
                timeout=5,
            )
            url = result.stdout.strip()

            # Parse the URL
            match = self.GITHUB_URL_REGEX.match(url)
            if not match:
                return None

            # Extract host, owner, and repo name
            host_https, host_ssh, owner, name = match.groups()
            host = host_https or host_ssh

            return GitHubInfo(
                repo_host=host,
                repo_owner=owner,
                repo_name=name,
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
            return None

    def get_repo_host(self) -> str:
        """Get the repository host (e.g., 'github.com').

        Returns:
            The repository host.

        Raises:
            ConfigError: If the host cannot be determined.
        """
        if self.data.host:
            return self.data.host

        inferred = self._infer_repo_github_info(self.get_remote())
        if inferred and inferred.repo_host:
            return inferred.repo_host

        raise ConfigError(
            "Could not determine repository host. "
            "Please run: charcoal repo host --set <host>"
        )

    def get_repo_owner(self) -> str:
        """Get the repository owner.

        Returns:
            The repository owner.

        Raises:
            ConfigError: If the owner cannot be determined.
        """
        if self.data.owner:
            return self.data.owner

        inferred = self._infer_repo_github_info(self.get_remote())
        if inferred and inferred.repo_owner:
            return inferred.repo_owner

        raise ConfigError(
            "Could not determine repository owner. "
            "Please run: charcoal repo owner --set <owner>"
        )

    def get_repo_name(self) -> str:
        """Get the repository name.

        Returns:
            The repository name.

        Raises:
            ConfigError: If the name cannot be determined.
        """
        if self.data.name:
            return self.data.name

        inferred = self._infer_repo_github_info(self.get_remote())
        if inferred and inferred.repo_name:
            return inferred.repo_name

        raise ConfigError(
            "Could not determine repository name. "
            "Please run: charcoal repo name --set <name>"
        )

    @classmethod
    def load(cls, override_path: Optional[str] = None) -> "RepoConfig":
        """Load repository configuration from disk or create with defaults.

        Args:
            override_path: Optional override path.

        Returns:
            A RepoConfig instance.

        Raises:
            PreconditionsFailedError: If not in a git repository.
        """
        config = SpiffyConfig.load(
            model_class=RepoConfigData,
            locations=[(".graphite_repo_config", "REPO")],
            default_factory=lambda: {},
            override_path=override_path,
            remove_if_empty=False,
            remove_if_invalid=False,
        )
        return cls(config)

    @classmethod
    def load_if_exists(cls, override_path: Optional[str] = None) -> Optional["RepoConfig"]:
        """Load repository configuration only if it exists.

        Args:
            override_path: Optional override path.

        Returns:
            A RepoConfig instance if the file exists, None otherwise.
        """
        config = SpiffyConfig.load_if_exists(
            model_class=RepoConfigData,
            locations=[(".graphite_repo_config", "REPO")],
            default_factory=lambda: {},
            override_path=override_path,
            remove_if_empty=False,
            remove_if_invalid=False,
        )
        return cls(config) if config else None
