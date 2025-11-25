"""Tests for repository configuration."""

import os
import tempfile
from unittest.mock import MagicMock, patch

import pytest

from charcoal.config.repo_config import (
    RepoConfigData,
    RepoConfigHelpers,
    _get_owner_and_name_from_url,
    _infer_repo_github_info,
    repo_config_factory,
)


def test_repo_config_data_model():
    """Test RepoConfigData model initialization."""
    data = RepoConfigData(
        owner="myowner",
        name="myrepo",
        trunk="main",
        remote="origin",
    )
    assert data.owner == "myowner"
    assert data.name == "myrepo"
    assert data.trunk == "main"
    assert data.remote == "origin"


def test_repo_config_data_with_alias():
    """Test RepoConfigData with field aliases."""
    data = RepoConfigData(**{
        "isGithubIntegrationEnabled": True,
        "lastFetchedPRInfoMs": 1234567890,
    })
    assert data.is_github_integration_enabled is True
    assert data.last_fetched_pr_info_ms == 1234567890


def test_get_owner_and_name_from_url_https():
    """Test parsing HTTPS URLs."""
    result = _get_owner_and_name_from_url("https://github.com/owner/repo")
    assert result is not None
    assert result["owner"] == "owner"
    assert result["name"] == "repo"
    assert result["host"] == "github.com"


def test_get_owner_and_name_from_url_https_with_git():
    """Test parsing HTTPS URLs with .git suffix."""
    result = _get_owner_and_name_from_url("https://github.com/owner/repo.git")
    assert result is not None
    assert result["owner"] == "owner"
    assert result["name"] == "repo"


def test_get_owner_and_name_from_url_ssh_colon():
    """Test parsing SSH URLs with colon."""
    result = _get_owner_and_name_from_url("git@github.com:owner/repo.git")
    assert result is not None
    assert result["owner"] == "owner"
    assert result["name"] == "repo"
    assert result["host"] == "github.com"


def test_get_owner_and_name_from_url_ssh_slash():
    """Test parsing SSH URLs with slash."""
    result = _get_owner_and_name_from_url("ssh://git@github.com/owner/repo.git")
    assert result is not None
    assert result["owner"] == "owner"
    assert result["name"] == "repo"


def test_get_owner_and_name_from_url_ssh_plus():
    """Test parsing SSH URLs with git+ssh."""
    result = _get_owner_and_name_from_url("git+ssh://git@github.com/owner/repo.git")
    assert result is not None
    assert result["owner"] == "owner"
    assert result["name"] == "repo"


def test_get_owner_and_name_from_url_enterprise():
    """Test parsing GitHub Enterprise URLs."""
    result = _get_owner_and_name_from_url("https://ghe.company.com/owner/repo")
    assert result is not None
    assert result["owner"] == "owner"
    assert result["name"] == "repo"
    assert result["host"] == "ghe.company.com"


def test_get_owner_and_name_from_url_invalid():
    """Test that invalid URLs return None."""
    result = _get_owner_and_name_from_url("not a valid url")
    assert result is None


def test_get_remote_default():
    """Test default remote."""
    data = RepoConfigData()
    helpers = RepoConfigHelpers(data, MagicMock())
    assert helpers.get_remote() == "origin"


def test_get_remote_configured():
    """Test configured remote."""
    data = RepoConfigData(remote="upstream")
    helpers = RepoConfigHelpers(data, MagicMock())
    assert helpers.get_remote() == "upstream"


def test_set_remote():
    """Test setting remote."""
    data = RepoConfigData()
    update_mock = MagicMock()
    helpers = RepoConfigHelpers(data, update_mock)

    helpers.set_remote("new-remote")
    update_mock.assert_called_once()


def test_graphite_initialized_false():
    """Test graphite_initialized when trunk is not set."""
    data = RepoConfigData()
    helpers = RepoConfigHelpers(data, MagicMock())
    assert helpers.graphite_initialized() is False


def test_graphite_initialized_true():
    """Test graphite_initialized when trunk is set."""
    data = RepoConfigData(trunk="main")
    helpers = RepoConfigHelpers(data, MagicMock())
    assert helpers.graphite_initialized() is True


def test_get_is_github_integration_enabled_default():
    """Test default GitHub integration enabled."""
    data = RepoConfigData()
    helpers = RepoConfigHelpers(data, MagicMock())
    assert helpers.get_is_github_integration_enabled() is True


def test_get_is_github_integration_enabled_configured():
    """Test configured GitHub integration."""
    data = RepoConfigData(is_github_integration_enabled=False)
    helpers = RepoConfigHelpers(data, MagicMock())
    assert helpers.get_is_github_integration_enabled() is False


def test_get_repo_host_configured():
    """Test getting repo host from config."""
    data = RepoConfigData(host="github.com")
    helpers = RepoConfigHelpers(data, MagicMock())
    assert helpers.get_repo_host() == "github.com"


def test_get_repo_owner_configured():
    """Test getting repo owner from config."""
    data = RepoConfigData(owner="myowner")
    helpers = RepoConfigHelpers(data, MagicMock())
    assert helpers.get_repo_owner() == "myowner"


def test_get_repo_name_configured():
    """Test getting repo name from config."""
    data = RepoConfigData(name="myrepo")
    helpers = RepoConfigHelpers(data, MagicMock())
    assert helpers.get_repo_name() == "myrepo"


def test_get_repo_host_inferred():
    """Test inferring repo host from git config."""
    data = RepoConfigData(remote="origin")
    update_mock = MagicMock()
    helpers = RepoConfigHelpers(data, update_mock)

    with patch("charcoal.config.repo_config._infer_repo_github_info") as mock_infer:
        mock_infer.return_value = {
            "owner": "testowner",
            "name": "testrepo",
            "host": "github.com",
        }
        host = helpers.get_repo_host()
        assert host == "github.com"


def test_get_repo_owner_inferred():
    """Test inferring repo owner from git config."""
    data = RepoConfigData(remote="origin")
    update_mock = MagicMock()
    helpers = RepoConfigHelpers(data, update_mock)

    with patch("charcoal.config.repo_config._infer_repo_github_info") as mock_infer:
        mock_infer.return_value = {
            "owner": "testowner",
            "name": "testrepo",
            "host": "github.com",
        }
        owner = helpers.get_repo_owner()
        assert owner == "testowner"


def test_get_repo_name_inferred():
    """Test inferring repo name from git config."""
    data = RepoConfigData(remote="origin")
    update_mock = MagicMock()
    helpers = RepoConfigHelpers(data, update_mock)

    with patch("charcoal.config.repo_config._infer_repo_github_info") as mock_infer:
        mock_infer.return_value = {
            "owner": "testowner",
            "name": "testrepo",
            "host": "github.com",
        }
        name = helpers.get_repo_name()
        assert name == "testrepo"


def test_infer_repo_github_info_success():
    """Test successful repo info inference."""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = "git@github.com:owner/repo.git"
        mock_run.return_value.text = "git@github.com:owner/repo.git"

        result = _infer_repo_github_info("origin")
        assert result is not None
        assert result["owner"] == "owner"
        assert result["name"] == "repo"


def test_infer_repo_github_info_git_failure():
    """Test handling of git command failure."""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value.returncode = 1
        mock_run.return_value.stdout = ""

        result = _infer_repo_github_info("origin")
        assert result is None


def test_repo_config_factory_load():
    """Test loading repo config through factory (without git repo)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config_path = os.path.join(tmpdir, ".graphite_repo_config")

        with patch("charcoal.config.base.resolve_path") as mock_resolve:
            mock_resolve.return_value = config_path
            config = repo_config_factory.load(override_path=config_path)
            assert config.data.owner is None
            assert config.data.trunk is None
