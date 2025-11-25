"""Path resolution utilities for configuration files and repository detection."""

import subprocess
from pathlib import Path


class GitRepositoryError(Exception):
    """Raised when git repository operations fail."""

    pass


def get_home_dir() -> Path:
    """Get the user's home directory.

    Returns:
        Path to the user's home directory.
    """
    return Path.home()


def get_repo_root() -> Path:
    """Get the .git directory of the current git repository.

    This function executes `git rev-parse --git-common-dir` to find the
    .git directory, which works correctly for both regular repositories
    and worktrees.

    Returns:
        Path to the .git directory (for storing repo-specific config files).

    Raises:
        GitRepositoryError: If not in a git repository or git command fails.
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--git-common-dir"],
            capture_output=True,
            text=True,
            check=True,
        )
        git_dir = Path(result.stdout.strip()).resolve()
        # The git-common-dir returns the .git directory path
        # This might be relative (like ".git") or absolute
        return git_dir
    except subprocess.CalledProcessError as e:
        raise GitRepositoryError(
            "No .git repository found. Are you in a git repository?"
        ) from e
    except FileNotFoundError as e:
        raise GitRepositoryError(
            "git command not found. Please ensure git is installed and in PATH."
        ) from e


def get_repo_root_or_none() -> Path | None:
    """Get the root directory of the current git repository, or None if not in a repo.

    Returns:
        Path to the repository root, or None if not in a git repository.
    """
    try:
        return get_repo_root()
    except GitRepositoryError:
        return None


def resolve_config_path(
    relative_path: str,
    relative_to: str,
    override: str | None = None,
) -> Path:
    """Resolve a configuration file path.

    Args:
        relative_path: The relative path to the config file.
        relative_to: Either 'USER_HOME' or 'REPO' to specify base directory.
        override: Optional absolute path override.

    Returns:
        Resolved absolute Path to the config file.

    Raises:
        GitRepositoryError: If relative_to is 'REPO' but not in a git repository.
        ValueError: If relative_to is not 'USER_HOME' or 'REPO'.
    """
    if override:
        return Path(override)

    if relative_to == "USER_HOME":
        return get_home_dir() / relative_path
    elif relative_to == "REPO":
        return get_repo_root() / relative_path
    else:
        raise ValueError(f"Invalid relative_to value: {relative_to}")


def find_config_path(
    locations: list[tuple[str, str]], override: str | None = None
) -> Path:
    """Find first existing config from locations or return first.

    Args:
        locations: List of (relative_path, relative_to) tuples to check.
        override: Optional absolute path override.

    Returns:
        Path to first existing config file, or first location if none exist.
    """
    if override:
        return Path(override)

    paths = []
    for relative_path, relative_to in locations:
        try:
            path = resolve_config_path(relative_path, relative_to)
            paths.append(path)
            if path.exists():
                return path
        except GitRepositoryError:
            # Skip locations that require a repo if we're not in one
            continue

    # Return the first path as the default if none exist
    if paths:
        return paths[0]

    # If we couldn't resolve any paths, raise an error
    raise ValueError("No valid config locations could be resolved")
