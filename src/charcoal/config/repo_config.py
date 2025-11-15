"""Repository configuration for Charcoal."""

import re
import subprocess
from typing import NamedTuple

from pydantic import BaseModel, Field

from charcoal.config.base import SpiffyConfig


class GitHubInfo(NamedTuple):
    """Parsed GitHub repository information."""

    repo_owner: str
    repo_name: str
    repo_host: str


class RepoConfigData(BaseModel):
    """Repository configuration data model."""

    host: str | None = None
    owner: str | None = None
    name: str | None = None
    trunk: str | None = None
    remote: str | None = None
    last_fetched_pr_info_ms: int | None = Field(default=None, alias="lastFetchedPRInfoMs")
    is_github_integration_enabled: bool | None = Field(
        default=None, alias="isGithubIntegrationEnabled"
    )

    model_config = {"populate_by_name": True}


class RepoConfig(SpiffyConfig[RepoConfigData]):
    """Repository configuration with helper methods."""

    def set_remote(self, remote: str) -> None:
        """Set the git remote name.

        Args:
            remote: The remote name (e.g., 'origin').
        """
        self.update(lambda data: setattr(data, "remote", remote))

    def set_trunk(self, trunk: str) -> None:
        """Set the trunk branch name.

        Args:
            trunk: The trunk branch name (e.g., 'main').
        """
        self.update(lambda data: setattr(data, "trunk", trunk))

    def set_is_github_integration_enabled(self, is_enabled: bool) -> None:
        """Set whether GitHub integration is enabled.

        Args:
            is_enabled: True to enable, False to disable.
        """
        self.update(lambda data: setattr(data, "is_github_integration_enabled", is_enabled))

    def get_remote(self) -> str:
        """Get the git remote name, defaulting to 'origin'.

        Returns:
            The remote name.
        """
        return self.data.remote or "origin"

    def get_is_github_integration_enabled(self) -> bool:
        """Get whether GitHub integration is enabled.

        Returns:
            True if enabled (default), False if disabled.
        """
        if self.data.is_github_integration_enabled is not None:
            return self.data.is_github_integration_enabled
        return True

    def graphite_initialized(self) -> bool:
        """Check if Graphite has been initialized (trunk is set).

        Returns:
            True if trunk branch is configured.
        """
        return self.data.trunk is not None

    def get_repo_host(self) -> str:
        """Get the repository host (e.g., 'github.com').

        Priority:
        1. Explicit host setting in config
        2. Inferred from git remote URL

        Returns:
            The repository host.

        Raises:
            ValueError: If host cannot be determined.
        """
        if self.data.host:
            return self.data.host

        inferred_info = self._infer_repo_github_info()
        if inferred_info:
            return inferred_info.repo_host

        raise ValueError(
            "Could not determine the host of this repo (e.g. 'github.com' in the repo "
            "'https://github.com/owner/repo'). Please run `gt repo owner --set <owner>` "
            "to manually set the repo owner."
        )

    def get_repo_owner(self) -> str:
        """Get the repository owner.

        Priority:
        1. Explicit owner setting in config
        2. Inferred from git remote URL

        Returns:
            The repository owner.

        Raises:
            ValueError: If owner cannot be determined.
        """
        if self.data.owner:
            return self.data.owner

        inferred_info = self._infer_repo_github_info()
        if inferred_info:
            return inferred_info.repo_owner

        raise ValueError(
            "Could not determine the owner of this repo (e.g. 'owner' in the repo "
            "'owner/repo'). Please run `gt repo owner --set <owner>` to manually "
            "set the repo owner."
        )

    def get_repo_name(self) -> str:
        """Get the repository name.

        Priority:
        1. Explicit name setting in config
        2. Inferred from git remote URL

        Returns:
            The repository name.

        Raises:
            ValueError: If name cannot be determined.
        """
        if self.data.name:
            return self.data.name

        inferred_info = self._infer_repo_github_info()
        if inferred_info:
            return inferred_info.repo_name

        raise ValueError(
            "Could not determine the name of this repo (e.g. 'repo' in the repo "
            "'owner/repo'). Please run `gt repo name --set <name>` to manually "
            "set the repo name."
        )

    def _infer_repo_github_info(self) -> GitHubInfo | None:
        """Infer GitHub repository information from the git remote URL.

        Returns:
            Parsed GitHub info, or None if it cannot be determined.

        Raises:
            ValueError: If remote URL is invalid or cannot be parsed.
        """
        remote = self.get_remote()

        try:
            result = subprocess.run(
                ["git", "config", "--get", f"remote.{remote}.url"],
                capture_output=True,
                text=True,
                check=True,
            )
            url = result.stdout.strip()
        except (subprocess.CalledProcessError, FileNotFoundError, Exception):
            raise ValueError(f"Failed to infer repo info from remote {remote}")

        if not url:
            raise ValueError(f"Failed to infer repo info from remote {remote}")

        parsed = self._parse_github_url(url)
        if parsed is None:
            raise ValueError(f"Failed to parse remote URL: {url}")

        return parsed

    @staticmethod
    def _parse_github_url(url: str) -> GitHubInfo | None:
        """Parse a GitHub URL to extract owner, name, and hostname.

        Supported formats:
        - https://github.com/owner/repo
        - https://github.com/owner/repo.git
        - github.com:owner/repo.git
        - git@github.com:owner/repo.git
        - ssh://git@github.com/owner/repo.git
        - git+ssh://git@github.com/owner/repo.git

        Args:
            url: The Git remote URL.

        Returns:
            Parsed GitHub info, or None if the URL format is not recognized.
        """
        # Complex regex that handles multiple Git URL formats
        # Pattern explanation:
        # - HTTPS: https://(.*)\/
        # - SSH with protocol: (?:git\+ssh:\/\/|ssh:\/\/)?
        # - SSH without protocol: (?:git@)?
        # - Hostname and separator: ([^:/]*)[:/]
        # - Owner: ([^/]+)
        # - Repo name with optional .git: (.+?)(?:\.git)?$
        pattern = r"(?:https://(.*)\/|(?:git\+ssh://|ssh://)?(?:git@)?([^:/]*)[:/])([^/]+)/(.+?)(?:\.git)?$"

        match = re.match(pattern, url)
        if not match:
            return None

        hostname1, hostname2, owner, repo = match.groups()
        hostname = hostname1 or hostname2

        return GitHubInfo(
            repo_owner=owner,
            repo_name=repo,
            repo_host=hostname,
        )

    @classmethod
    def load(cls, override_path: str | None = None) -> "RepoConfig":
        """Load repository configuration from disk or initialize with defaults.

        Args:
            override_path: Optional path override.

        Returns:
            A RepoConfig instance.
        """
        spf = super().load(
            model_class=RepoConfigData,
            initialize=lambda: {},
            default_locations=[(".graphite_repo_config", "REPO")],
            override_path=override_path,
            remove_if_empty=False,
            remove_if_invalid=False,
        )
        return cls(
            data=spf.data,
            path=spf.path,
            model_class=RepoConfigData,
            remove_if_empty=False,
        )

    @classmethod
    def load_if_exists(cls, override_path: str | None = None) -> "RepoConfig | None":
        """Load repository configuration only if it exists.

        Args:
            override_path: Optional path override.

        Returns:
            A RepoConfig instance if the file exists, None otherwise.
        """
        spf = super().load_if_exists(
            model_class=RepoConfigData,
            initialize=lambda: {},
            default_locations=[(".graphite_repo_config", "REPO")],
            override_path=override_path,
            remove_if_empty=False,
            remove_if_invalid=False,
        )
        if spf is None:
            return None
        return cls(
            data=spf.data,
            path=spf.path,
            model_class=RepoConfigData,
            remove_if_empty=False,
        )
