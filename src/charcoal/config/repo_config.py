"""Repository configuration for Charcoal."""

import re
import subprocess
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from .base import DefaultLocation, SpiffyConfig


class RepoConfigData(BaseModel):
    """Schema for repository configuration data."""
    model_config = ConfigDict(populate_by_name=True)

    host: Optional[str] = None
    owner: Optional[str] = None
    name: Optional[str] = None
    trunk: Optional[str] = None
    remote: Optional[str] = None
    last_fetched_pr_info_ms: Optional[int] = Field(
        default=None, alias="lastFetchedPRInfoMs"
    )
    is_github_integration_enabled: Optional[bool] = Field(
        default=None, alias="isGithubIntegrationEnabled"
    )


class RepoInfo:
    """Repository information extracted from remote URL."""
    def __init__(self, owner: str, name: str, host: str):
        self.owner = owner
        self.name = name
        self.host = host


class RepoConfig(SpiffyConfig[RepoConfigData]):
    """Repository configuration manager."""

    def __init__(self):
        """Initialize repository configuration."""
        super().__init__(
            model_class=RepoConfigData,
            default_locations=[
                DefaultLocation(
                    relative_path=".graphite_repo_config",
                    relative_to="REPO"
                )
            ],
            remove_if_empty=False,
            remove_if_invalid=False,
        )

    def set_remote(self, remote: str) -> None:
        """
        Set the remote name.

        Args:
            remote: Name of the git remote
        """
        def mutator(data: RepoConfigData) -> None:
            data.remote = remote
        self.update(mutator)

    def get_remote(self) -> str:
        """
        Get the remote name.

        Returns:
            Remote name (defaults to 'origin')
        """
        return self.data.remote or "origin"

    def set_trunk(self, trunk: str) -> None:
        """
        Set the trunk branch name.

        Args:
            trunk: Name of the trunk branch
        """
        def mutator(data: RepoConfigData) -> None:
            data.trunk = trunk
        self.update(mutator)

    def set_is_github_integration_enabled(self, is_enabled: bool) -> None:
        """
        Set whether GitHub integration is enabled.

        Args:
            is_enabled: True to enable, False to disable
        """
        def mutator(data: RepoConfigData) -> None:
            data.is_github_integration_enabled = is_enabled
        self.update(mutator)

    def get_is_github_integration_enabled(self) -> bool:
        """
        Check if GitHub integration is enabled.

        Returns:
            True if enabled (default), False otherwise
        """
        return self.data.is_github_integration_enabled if \
            self.data.is_github_integration_enabled is not None else True

    def graphite_initialized(self) -> bool:
        """
        Check if Graphite has been initialized in this repo.

        Returns:
            True if trunk is configured
        """
        return self.data.trunk is not None

    def get_repo_host(self) -> str:
        """
        Get the repository host (e.g., 'github.com').

        Returns:
            Repository host

        Raises:
            ValueError: If host cannot be determined
        """
        if self.data.host:
            return self.data.host

        inferred = self._infer_repo_github_info(self.get_remote())
        if inferred and inferred.host:
            return inferred.host

        raise ValueError(
            "Could not determine the host of this repo (e.g. 'github.com' in the "
            "repo 'https://github.com/danerwilliams/charcoal'). Please run "
            "`gt repo owner --set <owner>` to manually set the repo owner."
        )

    def get_repo_owner(self) -> str:
        """
        Get the repository owner.

        Returns:
            Repository owner

        Raises:
            ValueError: If owner cannot be determined
        """
        if self.data.owner:
            return self.data.owner

        inferred = self._infer_repo_github_info(self.get_remote())
        if inferred and inferred.owner:
            return inferred.owner

        raise ValueError(
            "Could not determine the owner of this repo (e.g. 'charcoal' in the "
            "repo 'danerwilliams/charcoal'). Please run `gt repo owner --set <owner>` "
            "to manually set the repo owner."
        )

    def get_repo_name(self) -> str:
        """
        Get the repository name.

        Returns:
            Repository name

        Raises:
            ValueError: If name cannot be determined
        """
        if self.data.name:
            return self.data.name

        inferred = self._infer_repo_github_info(self.get_remote())
        if inferred and inferred.name:
            return inferred.name

        raise ValueError(
            "Could not determine the name of this repo (e.g. 'charcoal' in the "
            "repo 'danerwilliams/charcoal'). Please run `gt repo name --set <owner>` "
            "to manually set the repo name."
        )

    def _infer_repo_github_info(self, remote: str) -> Optional[RepoInfo]:
        """
        Infer repository information from the remote URL.

        Args:
            remote: Name of the git remote

        Returns:
            RepoInfo if successful, None otherwise

        Raises:
            ValueError: If remote URL cannot be parsed
        """
        try:
            # Get the remote URL from git
            result = subprocess.run(
                ["git", "config", "--get", f"remote.{remote}.url"],
                capture_output=True,
                text=True,
                check=True
            )
            url = result.stdout.strip()

            if not url:
                raise ValueError(
                    f"Failed to infer the owner and name of this repo from remote "
                    f"{remote}. Please run `gt repo owner --set <owner>` and "
                    f"`gt repo name --set <name>` to manually set the repo owner/name."
                )

            # Parse the URL
            match = self._get_owner_and_name_from_url(url)
            if not match:
                raise ValueError(
                    f"Failed to infer the owner and name of this repo from remote "
                    f"{remote} \"{url}\". Please run `gt repo owner --set <owner>` and "
                    f"`gt repo name --set <name>` to manually set the repo owner/name. "
                    f"(e.g. in the repo 'danerwilliams/charcoal', 'charcoal' is the "
                    f"repo owner and 'charcoal' is the repo name)"
                )

            return match

        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            raise ValueError(f"Failed to get remote URL: {e}") from e

    def _get_owner_and_name_from_url(self, url: str) -> Optional[RepoInfo]:
        """
        Extract repo owner, name, and host from a remote URL.

        Supports various formats:
        - https://github.com/owner/repo
        - https://github.com/owner/repo.git
        - github.com:owner/repo.git
        - git@github.com:owner/repo.git
        - ssh:git@github.com:owner/repo.git
        - ssh://git@github.com/owner/repo.git
        - git+ssh:git@github.com:owner/repo.git

        Args:
            url: Git remote URL

        Returns:
            RepoInfo if URL can be parsed, None otherwise
        """
        # Pattern from ISL/Sapling
        pattern = (
            r"(?:https://(.*)\/|(?:git\+ssh:\/\/|ssh:\/\/)?(?:git@)?([^:/]*)[:/])"
            r"([^/]+)\/(.+?)(?:\.git)?$"
        )

        match = re.search(pattern, url)
        if not match:
            return None

        hostname1, hostname2, owner, name = match.groups()
        hostname = hostname1 or hostname2

        return RepoInfo(owner=owner, name=name, host=hostname)


def load_repo_config(path_override: Optional[str] = None) -> RepoConfig:
    """
    Load the repository configuration.

    Args:
        path_override: Optional path override

    Returns:
        Loaded RepoConfig instance
    """
    config = RepoConfig()
    config.load(path_override)
    return config


def load_repo_config_if_exists(path_override: Optional[str] = None) -> Optional[RepoConfig]:
    """
    Load the repository configuration if it exists.

    Args:
        path_override: Optional path override

    Returns:
        Loaded RepoConfig instance, or None if file doesn't exist
    """
    config = RepoConfig()
    return config.load_if_exists(path_override)
