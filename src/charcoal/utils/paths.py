"""Path resolution utilities for Charcoal configuration."""

import subprocess
from pathlib import Path
from typing import Optional


class RepoRootNotFoundError(Exception):
    """Raised when git repository root cannot be found."""
    pass


def get_repo_root() -> Path:
    """
    Get the git repository root directory using git rev-parse --git-common-dir.

    This matches the TypeScript implementation in preconditions.ts which calls:
    git rev-parse --git-common-dir

    Returns:
        Path: The repository root directory path

    Raises:
        RepoRootNotFoundError: If no git repository is found
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--git-common-dir"],
            capture_output=True,
            text=True,
            check=True,
        )
        repo_root = result.stdout.strip()
        if not repo_root:
            raise RepoRootNotFoundError("No .git repository found.")
        return Path(repo_root).resolve()
    except (subprocess.CalledProcessError, FileNotFoundError):
        raise RepoRootNotFoundError("No .git repository found.")


def get_repo_toplevel() -> Path:
    """
    Get the git repository top-level directory using git rev-parse --show-toplevel.

    This is the actual working tree root, not the .git directory.

    Returns:
        Path: The repository top-level directory path

    Raises:
        RepoRootNotFoundError: If no git repository is found
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=True,
        )
        repo_toplevel = result.stdout.strip()
        if not repo_toplevel:
            raise RepoRootNotFoundError("No .git repository found.")
        return Path(repo_toplevel).resolve()
    except (subprocess.CalledProcessError, FileNotFoundError):
        raise RepoRootNotFoundError("No .git repository found.")


def get_user_home() -> Path:
    """
    Get the user's home directory.

    Returns:
        Path: The user's home directory
    """
    return Path.home()


def resolve_config_path(
    relative_path: str,
    relative_to: str,
    path_override: Optional[str] = None,
) -> Path:
    """
    Resolve a configuration file path.

    Args:
        relative_path: The relative path to the config file
        relative_to: Either 'USER_HOME' or 'REPO'
        path_override: Optional absolute path override

    Returns:
        Path: The resolved absolute path

    Raises:
        ValueError: If relative_to is not valid
        RepoRootNotFoundError: If relative_to is 'REPO' and no repo found
    """
    if path_override:
        return Path(path_override).resolve()

    if relative_to == "USER_HOME":
        return get_user_home() / relative_path
    elif relative_to == "REPO":
        # For repo configs, we want the .git directory, not the toplevel
        # This matches the TypeScript behavior
        repo_root = get_repo_root()
        return repo_root / relative_path
    else:
        raise ValueError(f"Invalid relative_to value: {relative_to}")
