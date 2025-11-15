"""Repository configuration for Charcoal."""

import re
import subprocess
from typing import Optional

from pydantic import BaseModel, Field

from charcoal.config.base import SpiffyConfig
from charcoal.utils.paths import GitRepoError, get_repo_config_path


class RepoConfigData(BaseModel):
    """Pydantic model for repository configuration data."""

    # Branch settings
    trunk: str | None = None

    # PR settings
    pr_templates: dict[str, str] = Field(default_factory=dict)

    # Merge settings
    merge_when_ready: bool | None = None

    # Ignore patterns
    ignore_branches: list[str] = Field(default_factory=list)

    # Remote settings
    remote: str | None = None

    # GitHub repository info (parsed from remote URL)
    owner: str | None = None
    name: str | None = None


class RepoConfig(SpiffyConfig[RepoConfigData]):
    """Repository configuration manager.

    Manages repository-specific settings stored in .git/.graphite_repo_config
    """

    model_class = RepoConfigData
    remove_if_empty = False
    remove_if_invalid = False

    @classmethod
    def get_file_path(cls):
        """Get the file path for repo config.

        This is a method instead of a class variable because it depends on
        the git repository location, which may not be available at class definition time.
        """
        return get_repo_config_path()

    @classmethod
    def load(cls) -> "RepoConfig":
        """Load repository configuration from disk or create with defaults.

        Returns:
            A RepoConfig instance with loaded or default data.

        Raises:
            GitRepoError: If not in a git repository.
        """
        cls.file_path = cls.get_file_path()
        return super().load()

    @classmethod
    def load_if_exists(cls) -> Optional["RepoConfig"]:
        """Load repository configuration from disk if it exists.

        Returns:
            A RepoConfig instance if the file exists, None otherwise.

        Raises:
            GitRepoError: If not in a git repository.
        """
        cls.file_path = cls.get_file_path()
        return super().load_if_exists()

    @classmethod
    def get_default_data(cls) -> RepoConfigData:
        """Get default repository configuration.

        Returns:
            RepoConfigData with sensible defaults.
        """
        return RepoConfigData(
            trunk="main",
            remote="origin",
        )

    def get_trunk_branch(self) -> str:
        """Get the trunk branch name.

        Returns:
            The trunk branch name (default: 'main').
        """
        return self.data.trunk or "main"

    def get_remote_name(self) -> str:
        """Get the remote name.

        Returns:
            The remote name (default: 'origin').
        """
        return self.data.remote or "origin"

    def get_github_repo_info(self) -> tuple[str | None, str | None]:
        """Get the GitHub repository owner and name.

        If not cached in config, attempts to parse from git remote URL.

        Returns:
            Tuple of (owner, repo_name), or (None, None) if cannot be determined.
        """
        if self.data.owner and self.data.name:
            return (self.data.owner, self.data.name)

        # Try to parse from git remote URL
        try:
            remote_name = self.get_remote_name()
            result = subprocess.run(
                ["git", "remote", "get-url", remote_name],
                capture_output=True,
                text=True,
                check=True,
            )
            remote_url = result.stdout.strip()

            owner, name = self._parse_github_url(remote_url)
            if owner and name:
                # Cache in config
                self.update(owner=owner, name=name)
                return (owner, name)

        except (subprocess.CalledProcessError, GitRepoError):
            pass

        return (None, None)

    @staticmethod
    def _parse_github_url(url: str) -> tuple[str | None, str | None]:
        """Parse GitHub owner and repo name from a remote URL.

        Supports formats:
        - https://github.com/owner/repo.git
        - git@github.com:owner/repo.git
        - ssh://git@github.com/owner/repo.git
        - https://github.enterprise.com/owner/repo.git
        - git@github.enterprise.com:owner/repo.git

        Args:
            url: The git remote URL.

        Returns:
            Tuple of (owner, repo_name), or (None, None) if parsing fails.
        """
        # Remove .git suffix if present
        if url.endswith(".git"):
            url = url[:-4]

        # Pattern for various GitHub URL formats
        patterns = [
            # HTTPS format: https://github.com/owner/repo
            r"https?://(?:[^/]+/)?([^/]+)/([^/]+)/?$",
            # SSH format: git@github.com:owner/repo
            r"git@[^:]+:([^/]+)/([^/]+)/?$",
            # SSH URL format: ssh://git@github.com/owner/repo
            r"ssh://git@[^/]+/([^/]+)/([^/]+)/?$",
        ]

        for pattern in patterns:
            match = re.match(pattern, url)
            if match:
                owner = match.group(1)
                name = match.group(2)
                return (owner, name)

        return (None, None)

    def should_merge_when_ready(self) -> bool:
        """Check if merge-when-ready is enabled.

        Returns:
            True if merge-when-ready is enabled, False otherwise.
        """
        return self.data.merge_when_ready if self.data.merge_when_ready is not None else False
