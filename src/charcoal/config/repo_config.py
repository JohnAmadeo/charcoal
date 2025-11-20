"""Repository configuration for Charcoal."""

import re
import subprocess
from typing import Optional

from pydantic import BaseModel, Field

from .base import SpiffyConfig


class RepoConfigData(BaseModel):
    """Schema for repository configuration data."""

    host: Optional[str] = None
    owner: Optional[str] = None
    name: Optional[str] = None
    trunk: Optional[str] = None
    remote: Optional[str] = None
    last_fetched_pr_info_ms: Optional[int] = Field(None, alias="lastFetchedPRInfoMs")
    is_github_integration_enabled: Optional[bool] = Field(
        None, alias="isGithubIntegrationEnabled"
    )

    model_config = {"populate_by_name": True, "by_alias": True}


class RepoInfoError(Exception):
    """Raised when repository information cannot be determined."""

    pass


class RepoConfig(SpiffyConfig[RepoConfigData]):
    """Repository configuration manager."""

    @classmethod
    def load(
        cls,
        path_override: Optional[str] = None,
    ) -> "RepoConfig":
        """
        Load repo config from disk or initialize with defaults.

        Args:
            path_override: Optional absolute path override

        Returns:
            A RepoConfig instance
        """
        return super().load(
            model_class=RepoConfigData,
            default_locations=[(".graphite_repo_config", "REPO")],
            initialize=lambda: {},
            path_override=path_override,
            remove_if_empty=False,
            remove_if_invalid=False,
        )

    @classmethod
    def load_if_exists(
        cls,
        path_override: Optional[str] = None,
    ) -> Optional["RepoConfig"]:
        """
        Load repo config from disk only if it exists.

        Args:
            path_override: Optional absolute path override

        Returns:
            A RepoConfig instance if the file exists, None otherwise
        """
        return super().load_if_exists(
            model_class=RepoConfigData,
            default_locations=[(".graphite_repo_config", "REPO")],
            initialize=lambda: {},
            path_override=path_override,
            remove_if_empty=False,
            remove_if_invalid=False,
        )

    def set_remote(self, remote: str) -> None:
        """Set the remote name."""
        self.update(lambda data: setattr(data, "remote", remote))

    def get_remote(self) -> str:
        """Get the remote name, defaulting to 'origin'."""
        return self.data.remote or "origin"

    def set_trunk(self, trunk: str) -> None:
        """Set the trunk branch name."""
        self.update(lambda data: setattr(data, "trunk", trunk))

    def set_is_github_integration_enabled(self, is_enabled: bool) -> None:
        """Set whether GitHub integration is enabled."""
        self.update(
            lambda data: setattr(data, "is_github_integration_enabled", is_enabled)
        )

    def get_is_github_integration_enabled(self) -> bool:
        """Get whether GitHub integration is enabled, defaulting to True."""
        return (
            self.data.is_github_integration_enabled
            if self.data.is_github_integration_enabled is not None
            else True
        )

    def graphite_initialized(self) -> bool:
        """Check if Graphite has been initialized (trunk is set)."""
        return self.data.trunk is not None

    def get_repo_host(self) -> str:
        """
        Get the repository host (e.g., 'github.com').

        Returns:
            The repository host

        Raises:
            RepoInfoError: If the host cannot be determined
        """
        # First check if it's in the config
        if self.data.host:
            return self.data.host

        # Try to infer from the remote
        inferred_info = self._infer_repo_github_info(self.get_remote())
        if inferred_info and inferred_info["repo_host"]:
            return inferred_info["repo_host"]

        raise RepoInfoError(
            "Could not determine the host of this repo (e.g. 'github.com' in the repo "
            "'https://github.com/danerwilliams/charcoal'). Please run "
            "`gt repo host --set <host>` to manually set the repo host."
        )

    def get_repo_owner(self) -> str:
        """
        Get the repository owner (e.g., 'danerwilliams').

        Returns:
            The repository owner

        Raises:
            RepoInfoError: If the owner cannot be determined
        """
        # First check if it's in the config
        if self.data.owner:
            return self.data.owner

        # Try to infer from the remote
        inferred_info = self._infer_repo_github_info(self.get_remote())
        if inferred_info and inferred_info["repo_owner"]:
            return inferred_info["repo_owner"]

        raise RepoInfoError(
            "Could not determine the owner of this repo "
            "(e.g. 'danerwilliams' in the repo 'danerwilliams/charcoal'). "
            "Please run `gt repo owner --set <owner>` to manually set the "
            "repo owner."
        )

    def get_repo_name(self) -> str:
        """
        Get the repository name (e.g., 'charcoal').

        Returns:
            The repository name

        Raises:
            RepoInfoError: If the name cannot be determined
        """
        # First check if it's in the config
        if self.data.name:
            return self.data.name

        # Try to infer from the remote
        inferred_info = self._infer_repo_github_info(self.get_remote())
        if inferred_info and inferred_info["repo_name"]:
            return inferred_info["repo_name"]

        raise RepoInfoError(
            "Could not determine the name of this repo (e.g. 'charcoal' in the repo "
            "'danerwilliams/charcoal'). Please run "
            "`gt repo name --set <name>` to manually set the repo name."
        )

    def _infer_repo_github_info(
        self, remote: str
    ) -> Optional[dict[str, Optional[str]]]:
        """
        Infer repository information from the remote URL.

        Args:
            remote: The remote name (e.g., 'origin')

        Returns:
            A dict with repo_owner, repo_name, and repo_host, or None if inference fails
        """
        try:
            # Get the remote URL from git config
            result = subprocess.run(
                ["git", "config", "--get", f"remote.{remote}.url"],
                capture_output=True,
                text=True,
                check=True,
            )
            url = result.stdout.strip()
        except (subprocess.CalledProcessError, FileNotFoundError):
            return None

        if not url:
            return None

        # Parse the URL to extract owner, name, and host
        match = self._get_owner_and_name_from_url(url)
        if match:
            return {
                "repo_owner": match["owner"],
                "repo_name": match["name"],
                "repo_host": match["hostname"],
            }

        return None

    @staticmethod
    def _get_owner_and_name_from_url(url: str) -> Optional[dict[str, str]]:
        """
        Extract repo info from a remote URL.

        Supports various formats:
        - https://github.com/owner/repo
        - https://github.com/owner/repo.git
        - github.com:owner/repo.git
        - git@github.com:owner/repo.git
        - ssh:git@github.com:owner/repo.git
        - ssh://git@github.com/owner/repo.git
        - git+ssh:git@github.com:owner/repo.git

        Args:
            url: The remote URL

        Returns:
            A dict with name, owner, and hostname, or None if parsing fails
        """
        # This regex is ported from the TypeScript implementation
        pattern = r"(?:https://(.*)\/|(?:git\+ssh:\/\/|ssh:\/\/)?(?:git@)?([^:/]*)[:/])([^/]+)\/(.+?)(?:\.git)?$"
        match = re.search(pattern, url)

        if not match:
            return None

        hostname1, hostname2, owner, repo = match.groups()
        hostname = hostname1 if hostname1 else hostname2

        return {"owner": owner, "name": repo, "hostname": hostname}
