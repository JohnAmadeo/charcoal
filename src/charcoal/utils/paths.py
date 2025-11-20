"""Path resolution utilities for configuration files."""

import subprocess
from pathlib import Path
from typing import Optional


class PreconditionsFailedError(Exception):
    """Raised when preconditions are not met (e.g., not in a git repo)."""

    pass


def get_user_home() -> Path:
    """Get the user's home directory.

    Returns:
        Path to the user's home directory.
    """
    return Path.home()


def get_repo_root() -> Path:
    """Get the git repository root directory.

    Uses `git rev-parse --git-common-dir` to find the .git directory.

    Returns:
        Path to the repository root directory.

    Raises:
        PreconditionsFailedError: If not in a git repository.
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--git-common-dir"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        )
        git_common_dir = result.stdout.strip()
        return Path(git_common_dir).resolve()
    except subprocess.CalledProcessError:
        raise PreconditionsFailedError("No .git repository found.")
    except subprocess.TimeoutExpired:
        raise PreconditionsFailedError("Git command timed out.")
    except FileNotFoundError:
        raise PreconditionsFailedError("Git command not found. Is git installed?")


def resolve_config_path(
    relative_path: str,
    relative_to: str,
    override_path: Optional[str] = None,
) -> Path:
    """Resolve a configuration file path.

    Args:
        relative_path: The relative path to the config file (e.g., ".graphite_user_config").
        relative_to: Either "USER_HOME" or "REPO".
        override_path: Optional override path (e.g., from environment variable).

    Returns:
        Resolved absolute Path.

    Raises:
        PreconditionsFailedError: If relative_to is "REPO" and not in a git repository.
        ValueError: If relative_to is not "USER_HOME" or "REPO".
    """
    if override_path:
        return Path(override_path).expanduser().resolve()

    if relative_to == "USER_HOME":
        base = get_user_home()
    elif relative_to == "REPO":
        base = get_repo_root()
    else:
        raise ValueError(f"relative_to must be 'USER_HOME' or 'REPO', got: {relative_to}")

    return base / relative_path


def find_existing_config(
    locations: list[tuple[str, str]],
    override_path: Optional[str] = None,
) -> Path:
    """Find the first existing config file from a list of locations.

    Args:
        locations: List of (relative_path, relative_to) tuples.
        override_path: Optional override path.

    Returns:
        Path to the first existing config file, or the first location if none exist.

    Raises:
        PreconditionsFailedError: If any location is REPO-relative and not in a git repository.
    """
    if override_path:
        override = Path(override_path).expanduser().resolve()
        if override.exists():
            return override

    # Try to resolve all paths and find the first that exists
    for relative_path, relative_to in locations:
        try:
            path = resolve_config_path(relative_path, relative_to, override_path=None)
            if path.exists():
                return path
        except PreconditionsFailedError:
            # Skip REPO-relative paths if not in a git repo
            continue

    # If none exist, return the first location (will be created)
    relative_path, relative_to = locations[0]
    return resolve_config_path(relative_path, relative_to, override_path=override_path)
