"""Tests for path resolution utilities."""

import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from charcoal.utils.paths import (
    GitRepositoryError,
    find_config_path,
    get_home_dir,
    get_repo_root,
    get_repo_root_or_none,
    resolve_config_path,
)


def test_get_home_dir():
    """Test getting the home directory."""
    home = get_home_dir()
    assert isinstance(home, Path)
    assert home.exists()
    assert home.is_dir()


@patch("subprocess.run")
def test_get_repo_root_success(mock_run, tmp_path):
    """Test successfully getting the .git directory."""
    git_dir = tmp_path / ".git"
    mock_run.return_value = MagicMock(returncode=0, stdout=f"{git_dir}\n")

    result = get_repo_root()

    assert result == git_dir
    mock_run.assert_called_once_with(
        ["git", "rev-parse", "--git-common-dir"],
        capture_output=True,
        text=True,
        check=True,
    )


@patch("subprocess.run")
def test_get_repo_root_not_a_repo(mock_run):
    """Test error when not in a git repository."""
    mock_run.side_effect = subprocess.CalledProcessError(128, "git")

    with pytest.raises(GitRepositoryError, match="No .git repository found"):
        get_repo_root()


@patch("subprocess.run")
def test_get_repo_root_git_not_found(mock_run):
    """Test error when git command is not found."""
    mock_run.side_effect = FileNotFoundError()

    with pytest.raises(GitRepositoryError, match="git command not found"):
        get_repo_root()


@patch("subprocess.run")
def test_get_repo_root_or_none_success(mock_run, tmp_path):
    """Test get_repo_root_or_none returns .git directory on success."""
    git_dir = tmp_path / ".git"
    mock_run.return_value = MagicMock(returncode=0, stdout=f"{git_dir}\n")

    result = get_repo_root_or_none()

    assert result == git_dir


@patch("subprocess.run")
def test_get_repo_root_or_none_returns_none_on_error(mock_run):
    """Test get_repo_root_or_none returns None on error."""
    mock_run.side_effect = subprocess.CalledProcessError(128, "git")

    result = get_repo_root_or_none()

    assert result is None


def test_resolve_config_path_user_home(tmp_path, monkeypatch):
    """Test resolving config path relative to user home."""
    monkeypatch.setattr("charcoal.utils.paths.Path.home", lambda: tmp_path)

    result = resolve_config_path(".config", "USER_HOME")

    assert result == tmp_path / ".config"


@patch("charcoal.utils.paths.get_repo_root")
def test_resolve_config_path_repo(mock_get_repo_root, tmp_path):
    """Test resolving config path relative to repo."""
    mock_get_repo_root.return_value = tmp_path

    result = resolve_config_path(".git/config", "REPO")

    assert result == tmp_path / ".git/config"


def test_resolve_config_path_with_override(tmp_path):
    """Test resolving config path with override."""
    override = tmp_path / "override.json"

    result = resolve_config_path(".config", "USER_HOME", override=str(override))

    assert result == override


def test_resolve_config_path_invalid_relative_to():
    """Test error with invalid relative_to value."""
    with pytest.raises(ValueError, match="Invalid relative_to value"):
        resolve_config_path(".config", "INVALID")


@patch("charcoal.utils.paths.get_repo_root")
def test_resolve_config_path_not_in_repo(mock_get_repo_root):
    """Test error when trying to resolve REPO path but not in a repo."""
    mock_get_repo_root.side_effect = GitRepositoryError("Not in a repo")

    with pytest.raises(GitRepositoryError):
        resolve_config_path(".config", "REPO")


def test_find_config_path_with_override(tmp_path):
    """Test finding config path with override."""
    override = tmp_path / "override.json"

    result = find_config_path([(".config", "USER_HOME")], override=str(override))

    assert result == override


def test_find_config_path_returns_existing(tmp_path, monkeypatch):
    """Test finding config path returns the first existing file."""
    monkeypatch.setattr("charcoal.utils.paths.Path.home", lambda: tmp_path)

    # Create the second location
    _ = tmp_path / ".config1"  # First location doesn't exist
    config2 = tmp_path / ".config2"
    config2.touch()

    result = find_config_path([(".config1", "USER_HOME"), (".config2", "USER_HOME")])

    assert result == config2


def test_find_config_path_returns_first_if_none_exist(tmp_path, monkeypatch):
    """Test finding config path returns first location if none exist."""
    monkeypatch.setattr("charcoal.utils.paths.Path.home", lambda: tmp_path)

    result = find_config_path([(".config1", "USER_HOME"), (".config2", "USER_HOME")])

    assert result == tmp_path / ".config1"


@patch("charcoal.utils.paths.get_repo_root")
def test_find_config_path_skips_invalid_repo_locations(
    mock_get_repo_root, tmp_path, monkeypatch
):
    """Test find_config_path skips REPO locations when not in repo."""
    monkeypatch.setattr("charcoal.utils.paths.Path.home", lambda: tmp_path)
    mock_get_repo_root.side_effect = GitRepositoryError("Not in a repo")

    # First location requires repo (will be skipped), second is user home
    result = find_config_path([(".git/config", "REPO"), (".config", "USER_HOME")])

    assert result == tmp_path / ".config"
