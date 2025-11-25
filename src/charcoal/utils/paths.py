"""Path resolution utilities for Charcoal."""

import os
import subprocess
from pathlib import Path
from typing import Optional


def get_git_repo_root() -> str:
    """
    Get the root directory of the current Git repository.

    Uses `git rev-parse --git-common-dir` to find the .git directory.

    Returns:
        str: Path to the Git repository root

    Raises:
        RuntimeError: If not in a Git repository or git command fails
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--git-common-dir"],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError("Not in a git repository")

        git_dir = result.stdout.strip()
        if not git_dir:
            raise RuntimeError("git rev-parse returned empty string")

        # If git_dir is relative, make it absolute using --show-toplevel
        if not os.path.isabs(git_dir):
            result = subprocess.run(
                ["git", "rev-parse", "--show-toplevel"],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0:
                raise RuntimeError("Could not determine repository root")
            repo_root = result.stdout.strip()
            git_dir = os.path.join(repo_root, git_dir)

        return git_dir
    except (FileNotFoundError, OSError) as e:
        raise RuntimeError(f"Failed to get git repo root: {e}")


def resolve_path(
    relative_path: str,
    relative_to: str = "HOME",
    override_path: Optional[str] = None,
) -> str:
    """
    Resolve a path relative to a base location.

    Args:
        relative_path: The relative path component (e.g., '.graphite_user_config')
        relative_to: Base location - either 'HOME' or 'REPO'
        override_path: If provided, this takes precedence over resolution

    Returns:
        str: The absolute path

    Raises:
        ValueError: If relative_to is invalid or repo root cannot be determined
    """
    if override_path:
        return override_path

    if relative_to == "HOME":
        base = Path.home()
    elif relative_to == "REPO":
        base = Path(get_git_repo_root())
    else:
        raise ValueError(f"Invalid relative_to value: {relative_to}")

    return str(base / relative_path)


def get_home_dir() -> Path:
    """Get the user's home directory."""
    return Path.home()
