"""Path resolution utilities for Charcoal configuration."""

import os
import subprocess
from pathlib import Path


class GitRepoError(Exception):
    """Exception raised when git repository operations fail."""

    pass


def get_home_dir() -> Path:
    """Get the user's home directory.

    Returns:
        Path to the user's home directory.
    """
    return Path.home()


def get_repo_root() -> Path:
    """Get the root directory of the current git repository.

    Returns:
        Path to the git repository root.

    Raises:
        GitRepoError: If not in a git repository or git is not available.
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
        raise GitRepoError("Not in a git repository or git is not available") from e


def get_git_dir() -> Path:
    """Get the .git directory of the current git repository.

    For normal repositories, this is <repo_root>/.git
    For worktrees, this points to the worktree's git directory.

    Returns:
        Path to the .git directory.

    Raises:
        GitRepoError: If not in a git repository or git is not available.
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--git-common-dir"],
            capture_output=True,
            text=True,
            check=True,
        )
        git_dir = Path(result.stdout.strip())
        # If git-common-dir is relative, resolve it relative to cwd
        if not git_dir.is_absolute():
            git_dir = Path.cwd() / git_dir
        return git_dir.resolve()
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        raise GitRepoError("Not in a git repository or git is not available") from e


def resolve_config_path(
    default_path: Path,
    env_var: str | None = None,
    fallback_paths: list[Path] | None = None,
) -> Path:
    """Resolve a configuration file path with priority system.

    Priority order:
    1. Environment variable override (if provided and set)
    2. Existing file from fallback_paths (if provided)
    3. Default path

    Args:
        default_path: The default path to use if no override or fallback exists.
        env_var: Optional environment variable name to check for override.
        fallback_paths: Optional list of paths to check for existing files.

    Returns:
        The resolved configuration file path.
    """
    # Priority 1: Environment variable override
    if env_var and (override := os.environ.get(env_var)):
        return Path(override)

    # Priority 2: Existing file from fallback paths
    if fallback_paths:
        for path in fallback_paths:
            if path.exists():
                return path

    # Priority 3: Default path
    return default_path


def get_user_config_path() -> Path:
    """Get the path to the user configuration file.

    Checks GRAPHITE_USER_CONFIG_PATH environment variable first,
    then falls back to ~/.graphite_user_config

    Returns:
        Path to the user configuration file.
    """
    return resolve_config_path(
        default_path=get_home_dir() / ".graphite_user_config",
        env_var="GRAPHITE_USER_CONFIG_PATH",
    )


def get_repo_config_path() -> Path:
    """Get the path to the repository configuration file.

    Returns:
        Path to the repository configuration file (.git/.graphite_repo_config).

    Raises:
        GitRepoError: If not in a git repository.
    """
    return get_git_dir() / ".graphite_repo_config"


def get_survey_config_path() -> Path:
    """Get the path to the survey responses configuration file.

    Returns:
        Path to the survey configuration file (~/.graphite_beta_survey).
    """
    return get_home_dir() / ".graphite_beta_survey"


def get_upgrade_message_config_path() -> Path:
    """Get the path to the upgrade message configuration file.

    Returns:
        Path to the upgrade message configuration file (~/.graphite_upgrade_message).
    """
    return get_home_dir() / ".graphite_upgrade_message"


def get_continuation_config_path() -> Path:
    """Get the path to the continuation configuration file.

    Returns:
        Path to the continuation configuration file (.gtcontinue in repo root).

    Raises:
        GitRepoError: If not in a git repository.
    """
    return get_repo_root() / ".gtcontinue"
