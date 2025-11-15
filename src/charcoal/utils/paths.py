"""Path resolution utilities for configuration files."""

import subprocess
from pathlib import Path
from typing import Literal


class GitRepoNotFoundError(Exception):
    """Raised when a git repository is not found."""

    pass


def get_home_dir() -> Path:
    """Get the user's home directory.

    Returns:
        Path to the user's home directory.
    """
    return Path.home()


def get_repo_root() -> Path:
    """Get the git repository root directory.

    This uses `git rev-parse --show-toplevel` to find the working tree root.

    Returns:
        Path to the repository root directory.

    Raises:
        GitRepoNotFoundError: If not in a git repository.
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=True,
        )
        return Path(result.stdout.strip())
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        raise GitRepoNotFoundError("No .git repository found.") from e


def get_git_common_dir() -> Path:
    """Get the git common directory (for worktrees).

    This uses `git rev-parse --git-common-dir` to find the .git directory.

    Returns:
        Path to the git common directory.

    Raises:
        GitRepoNotFoundError: If not in a git repository.
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--git-common-dir"],
            capture_output=True,
            text=True,
            check=True,
        )
        return Path(result.stdout.strip())
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        raise GitRepoNotFoundError("No .git repository found.") from e


def resolve_config_path(
    relative_path: str,
    relative_to: Literal["USER_HOME", "REPO"],
    override_path: str | None = None,
) -> Path:
    """Resolve a configuration file path.

    Args:
        relative_path: Path relative to the base location.
        relative_to: Base location - either USER_HOME or REPO.
        override_path: Optional override path (takes precedence).

    Returns:
        Resolved absolute path.

    Raises:
        GitRepoNotFoundError: If relative_to is REPO and not in a git repository.
    """
    if override_path:
        return Path(override_path)

    if relative_to == "USER_HOME":
        base = get_home_dir()
    else:  # REPO
        base = get_git_common_dir()

    return base / relative_path


def find_existing_config_path(
    default_locations: list[tuple[str, Literal["USER_HOME", "REPO"]]],
    override_path: str | None = None,
) -> Path:
    """Find the first existing configuration file path, or return the first default.

    This supports fallback from multiple locations (e.g., new path, then legacy path).

    Args:
        default_locations: List of (relative_path, relative_to) tuples to check.
        override_path: Optional override path (takes highest precedence).

    Returns:
        Path to the first existing config file, or the first default location.

    Raises:
        GitRepoNotFoundError: If any location is relative to REPO and not in a git repository.
    """
    # Build list of candidate paths
    candidate_paths = []

    if override_path:
        candidate_paths.append(Path(override_path))

    for relative_path, relative_to in default_locations:
        try:
            path = resolve_config_path(relative_path, relative_to)
            candidate_paths.append(path)
        except GitRepoNotFoundError:
            # If we can't resolve a REPO path, skip it
            continue

    # Return first existing path, or first candidate if none exist
    for path in candidate_paths:
        if path.exists():
            return path

    # No existing file found, return first candidate (or override if provided)
    if candidate_paths:
        return candidate_paths[0]

    # This should not happen if default_locations is non-empty
    raise ValueError("No valid configuration paths available")
