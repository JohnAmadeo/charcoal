"""Repository configuration management for Charcoal."""

import re
import subprocess
from typing import Optional

from pydantic import BaseModel, Field

from charcoal.config.base import ConfigFactory


class RepoConfigData(BaseModel):
    """Schema for repository configuration."""

    host: Optional[str] = None
    owner: Optional[str] = None
    name: Optional[str] = None
    trunk: Optional[str] = None
    remote: Optional[str] = None
    last_fetched_pr_info_ms: Optional[int] = Field(None, alias="lastFetchedPRInfoMs")
    is_github_integration_enabled: Optional[bool] = Field(None, alias="isGithubIntegrationEnabled")

    class Config:
        populate_by_name = True


class RepoConfigHelpers:
    """Helper functions for repository configuration."""

    def __init__(self, data: RepoConfigData, update_fn):
        """Initialize with config data."""
        self.data = data
        self.update_fn = update_fn

    def set_remote(self, remote: str) -> None:
        """Set the git remote."""
        def mutator(data):
            data.remote = remote
        self.update_fn(mutator)

    def get_remote(self) -> str:
        """Get the git remote (defaults to 'origin')."""
        return self.data.remote or "origin"

    def set_trunk(self, trunk: str) -> None:
        """Set the trunk branch."""
        def mutator(data):
            data.trunk = trunk
        self.update_fn(mutator)

    def set_is_github_integration_enabled(self, is_enabled: bool) -> None:
        """Set whether GitHub integration is enabled."""
        def mutator(data):
            data.is_github_integration_enabled = is_enabled
        self.update_fn(mutator)

    def get_is_github_integration_enabled(self) -> bool:
        """Check if GitHub integration is enabled (defaults to True)."""
        return self.data.is_github_integration_enabled if self.data.is_github_integration_enabled is not None else True

    def graphite_initialized(self) -> bool:
        """Check if Graphite is initialized (i.e., trunk is set)."""
        return bool(self.data.trunk)

    def get_repo_host(self) -> str:
        """Get the repository host (e.g., 'github.com')."""
        if self.data.host:
            return self.data.host

        inferred = _infer_repo_github_info(self.data.remote or "origin")
        if inferred and inferred["host"]:
            return inferred["host"]

        raise ValueError(
            "Could not determine the host of this repo (e.g. 'github.com' in the repo "
            "'https://github.com/danerwilliams/charcoal'). Please run `gt repo owner --set <owner>` "
            "to manually set the repo owner."
        )

    def get_repo_owner(self) -> str:
        """Get the repository owner."""
        if self.data.owner:
            return self.data.owner

        inferred = _infer_repo_github_info(self.data.remote or "origin")
        if inferred and inferred["owner"]:
            return inferred["owner"]

        raise ValueError(
            "Could not determine the owner of this repo (e.g. 'charcoal' in the repo "
            "'danerwilliams/charcoal'). Please run `gt repo owner --set <owner>` "
            "to manually set the repo owner."
        )

    def get_repo_name(self) -> str:
        """Get the repository name."""
        if self.data.name:
            return self.data.name

        inferred = _infer_repo_github_info(self.data.remote or "origin")
        if inferred and inferred["name"]:
            return inferred["name"]

        raise ValueError(
            "Could not determine the name of this repo (e.g. 'charcoal' in the repo "
            "'danerwilliams/charcoal'). Please run `gt repo name --set <name>` "
            "to manually set the repo name."
        )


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

    Or similar with GitHub Enterprise hostnames.
    """
    pattern = (
        r"(?:https:\/\/(.*)\/|(?:git\+ssh:\/\/|ssh:\/\/)?(?:git@)?([^:/]*)[:/])"
        r"([^/]+)\/(.+?)(?:\.git)?$"
    )
    match = re.search(pattern, url)

    if not match:
        return None

    _, hostname1, hostname2, owner, repo = match.groups()
    hostname = hostname1 or hostname2

    return {
        "owner": owner,
        "name": repo,
        "host": hostname,
    }


def _infer_repo_github_info(remote: str) -> Optional[dict[str, str]]:
    """
    Infer repository GitHub information from a git remote.

    Assumes the remote to fetch from is the same as the remote to push to.
    """
    try:
        result = subprocess.run(
            ["git", "config", "--get", f"remote.{remote}.url"],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            return None

        url = result.stdout.strip()
        if not url:
            return None

        return _get_owner_and_name_from_url(url)
    except (FileNotFoundError, OSError):
        return None


def create_repo_config_factory() -> ConfigFactory[RepoConfigData, RepoConfigHelpers]:
    """Create a factory for repository configuration."""
    # This is a holder that will be filled in when load is called
    update_fn_holder = {}

    def helper_factory(data: RepoConfigData):
        def get_update_fn():
            # Get the update function from the holder (it's set after config creation)
            if "update_fn" in update_fn_holder:
                return update_fn_holder["update_fn"]
            # Fallback: create a no-op
            return lambda mutator: None

        return RepoConfigHelpers(data, get_update_fn)

    factory = ConfigFactory(
        model_class=RepoConfigData,
        default_locations=[
            (".graphite_repo_config", "REPO"),
        ],
        initialize=lambda: {},
        helper_functions=helper_factory,
        remove_if_empty=False,
        remove_if_invalid=False,
    )

    # Patch the load method to capture and store the update function
    original_load = factory.load

    def patched_load(override_path=None):
        config = original_load(override_path)
        update_fn_holder["update_fn"] = config._update_fn_ref
        return config

    factory.load = patched_load

    return factory


# Global factory instance
repo_config_factory = create_repo_config_factory()
