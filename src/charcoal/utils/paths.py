"""Path resolution utilities for Charcoal configuration system."""

import subprocess
from pathlib import Path
from typing import Optional


class RepoRootNotFoundError(Exception):
    """Raised when git repository root cannot be found."""
    pass


def get_repo_root() -> Path:
    """
    Get the git repository root directory.

    Uses git rev-parse --git-common-dir to find the .git directory location.

    Returns:
        Path to the repository root directory

    Raises:
        RepoRootNotFoundError: If not in a git repository
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--git-common-dir"],
            capture_output=True,
            text=True,
            check=True,
        )
        git_dir = result.stdout.strip()

        # git-common-dir returns the .git directory path
        # We need to return the parent (repo root) for most cases
        # But handle both absolute and relative paths
        git_path = Path(git_dir)

        # If it's an absolute path, use it directly
        if git_path.is_absolute():
            return git_path

        # If relative, resolve from current directory
        return Path.cwd() / git_path

    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        raise RepoRootNotFoundError("No .git repository found.") from e


def get_user_home() -> Path:
    """
    Get the user's home directory.

    Returns:
        Path to the user's home directory
    """
    return Path.home()


def resolve_config_path(
    relative_path: str,
    relative_to: str,
    path_override: Optional[str] = None
) -> Path:
    """
    Resolve a configuration file path.

    Args:
        relative_path: The relative path to the config file
        relative_to: Either 'USER_HOME' or 'REPO'
        path_override: Optional absolute path override

    Returns:
        Resolved absolute path to the config file

    Raises:
        RepoRootNotFoundError: If relative_to is 'REPO' and not in a git repository
    """
    if path_override:
        return Path(path_override)

    if relative_to == "USER_HOME":
        return get_user_home() / relative_path
    elif relative_to == "REPO":
        return get_repo_root() / relative_path
    else:
        raise ValueError(f"Invalid relative_to value: {relative_to}")
