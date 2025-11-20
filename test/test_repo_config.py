"""Tests for repository configuration."""

import json
import subprocess
from unittest.mock import MagicMock, patch

import pytest

from charcoal.config.base import ConfigError
from charcoal.config.repo_config import RepoConfig


class TestRepoConfigBasics:
    """Test basic RepoConfig functionality."""

    def test_load_creates_empty_config(self, tmp_path):
        """Test that load creates an empty config if it doesn't exist."""
        config_path = tmp_path / ".graphite_repo_config"

        config = RepoConfig.load(override_path=str(config_path))

        assert config.data.trunk is None
        assert config.data.remote is None
        assert config.data.owner is None

    def test_load_reads_existing_config(self, tmp_path):
        """Test that load reads an existing repo config."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(
            json.dumps(
                {
                    "trunk": "main",
                    "remote": "origin",
                    "owner": "testuser",
                    "name": "testrepo",
                    "host": "github.com",
                }
            )
        )

        config = RepoConfig.load(override_path=str(config_path))

        assert config.data.trunk == "main"
        assert config.data.remote == "origin"
        assert config.data.owner == "testuser"
        assert config.data.name == "testrepo"
        assert config.data.host == "github.com"


class TestRepoConfigHelpers:
    """Test helper methods."""

    def test_get_remote_defaults_to_origin(self, tmp_path):
        """Test that get_remote defaults to 'origin'."""
        config_path = tmp_path / ".graphite_repo_config"

        config = RepoConfig.load(override_path=str(config_path))
        assert config.get_remote() == "origin"

    def test_get_remote_returns_configured_value(self, tmp_path):
        """Test that get_remote returns configured value."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({"remote": "upstream"}))

        config = RepoConfig.load(override_path=str(config_path))
        assert config.get_remote() == "upstream"

    def test_set_remote(self, tmp_path):
        """Test setting remote."""
        config_path = tmp_path / ".graphite_repo_config"

        config = RepoConfig.load(override_path=str(config_path))
        config.set_remote("upstream")

        assert config.data.remote == "upstream"
        saved_data = json.loads(config_path.read_text())
        assert saved_data["remote"] == "upstream"

    def test_set_trunk(self, tmp_path):
        """Test setting trunk branch."""
        config_path = tmp_path / ".graphite_repo_config"

        config = RepoConfig.load(override_path=str(config_path))
        config.set_trunk("main")

        assert config.data.trunk == "main"
        saved_data = json.loads(config_path.read_text())
        assert saved_data["trunk"] == "main"

    def test_graphite_initialized_false_when_no_trunk(self, tmp_path):
        """Test that graphite_initialized returns False when trunk not set."""
        config_path = tmp_path / ".graphite_repo_config"

        config = RepoConfig.load(override_path=str(config_path))
        assert config.graphite_initialized() is False

    def test_graphite_initialized_true_when_trunk_set(self, tmp_path):
        """Test that graphite_initialized returns True when trunk is set."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({"trunk": "main"}))

        config = RepoConfig.load(override_path=str(config_path))
        assert config.graphite_initialized() is True


class TestRepoConfigGitHubIntegration:
    """Test GitHub integration settings."""

    def test_get_is_github_integration_enabled_defaults_to_true(self, tmp_path):
        """Test that GitHub integration defaults to enabled."""
        config_path = tmp_path / ".graphite_repo_config"

        config = RepoConfig.load(override_path=str(config_path))
        assert config.get_is_github_integration_enabled() is True

    def test_get_is_github_integration_enabled_returns_configured_value(self, tmp_path):
        """Test that GitHub integration returns configured value."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({"isGithubIntegrationEnabled": False}))

        config = RepoConfig.load(override_path=str(config_path))
        assert config.get_is_github_integration_enabled() is False

    def test_set_is_github_integration_enabled(self, tmp_path):
        """Test setting GitHub integration."""
        config_path = tmp_path / ".graphite_repo_config"

        config = RepoConfig.load(override_path=str(config_path))
        config.set_is_github_integration_enabled(False)

        assert config.data.is_github_integration_enabled is False
        saved_data = json.loads(config_path.read_text())
        assert saved_data["isGithubIntegrationEnabled"] is False


class TestRepoConfigGitHubUrlParsing:
    """Test GitHub URL parsing and inference."""

    def test_infer_https_url(self, tmp_path):
        """Test inferring GitHub info from HTTPS URL."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="https://github.com/owner/repo.git\n", returncode=0
            )

            info = config._infer_repo_github_info("origin")

            assert info is not None
            assert info.repo_host == "github.com"
            assert info.repo_owner == "owner"
            assert info.repo_name == "repo"

    def test_infer_ssh_url(self, tmp_path):
        """Test inferring GitHub info from SSH URL."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="git@github.com:owner/repo.git\n", returncode=0
            )

            info = config._infer_repo_github_info("origin")

            assert info is not None
            assert info.repo_host == "github.com"
            assert info.repo_owner == "owner"
            assert info.repo_name == "repo"

    def test_infer_github_enterprise_url(self, tmp_path):
        """Test inferring GitHub info from GitHub Enterprise URL."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="https://ghe.company.com/owner/repo.git\n", returncode=0
            )

            info = config._infer_repo_github_info("origin")

            assert info is not None
            assert info.repo_host == "ghe.company.com"
            assert info.repo_owner == "owner"
            assert info.repo_name == "repo"

    def test_infer_returns_none_for_invalid_url(self, tmp_path):
        """Test that inference returns None for invalid URLs."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(stdout="not-a-valid-url\n", returncode=0)

            info = config._infer_repo_github_info("origin")
            assert info is None

    def test_infer_returns_none_on_git_error(self, tmp_path):
        """Test that inference returns None when git command fails."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(1, "git")

            info = config._infer_repo_github_info("origin")
            assert info is None


class TestRepoConfigGetters:
    """Test getter methods for owner, name, and host."""

    def test_get_repo_owner_returns_configured_value(self, tmp_path):
        """Test that get_repo_owner returns configured value."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({"owner": "myowner"}))

        config = RepoConfig.load(override_path=str(config_path))
        assert config.get_repo_owner() == "myowner"

    def test_get_repo_owner_infers_from_git(self, tmp_path):
        """Test that get_repo_owner infers from git remote."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="https://github.com/inferredowner/repo.git\n", returncode=0
            )

            assert config.get_repo_owner() == "inferredowner"

    def test_get_repo_owner_raises_when_cannot_determine(self, tmp_path):
        """Test that get_repo_owner raises ConfigError when it cannot determine owner."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(1, "git")

            with pytest.raises(ConfigError, match="Could not determine repository owner"):
                config.get_repo_owner()

    def test_get_repo_name_returns_configured_value(self, tmp_path):
        """Test that get_repo_name returns configured value."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({"name": "myrepo"}))

        config = RepoConfig.load(override_path=str(config_path))
        assert config.get_repo_name() == "myrepo"

    def test_get_repo_name_infers_from_git(self, tmp_path):
        """Test that get_repo_name infers from git remote."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="https://github.com/owner/inferredrepo.git\n", returncode=0
            )

            assert config.get_repo_name() == "inferredrepo"

    def test_get_repo_host_returns_configured_value(self, tmp_path):
        """Test that get_repo_host returns configured value."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({"host": "ghe.company.com"}))

        config = RepoConfig.load(override_path=str(config_path))
        assert config.get_repo_host() == "ghe.company.com"

    def test_get_repo_host_infers_from_git(self, tmp_path):
        """Test that get_repo_host infers from git remote."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="https://github.com/owner/repo.git\n", returncode=0
            )

            assert config.get_repo_host() == "github.com"
