"""Tests for repository configuration."""

import json

import pytest

from charcoal.config.repo_config import RepoConfig, RepoInfoError


class TestRepoConfig:
    """Tests for RepoConfig."""

    def test_load_creates_empty_config_by_default(self, tmp_path):
        """Test loading creates an empty config with defaults."""
        config_path = tmp_path / ".graphite_repo_config"

        config = RepoConfig.load(path_override=str(config_path))

        assert config.data.trunk is None
        assert config.data.remote is None
        assert config.data.owner is None

    def test_get_remote_returns_origin_by_default(self, tmp_path):
        """Test getting remote returns 'origin' by default."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(path_override=str(config_path))

        assert config.get_remote() == "origin"

    def test_set_remote_updates_config(self, tmp_path):
        """Test setting remote updates the config."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(path_override=str(config_path))

        config.set_remote("upstream")

        assert config.data.remote == "upstream"
        assert config.get_remote() == "upstream"

        # Check persisted
        persisted = json.loads(config_path.read_text())
        assert persisted["remote"] == "upstream"

    def test_set_trunk_updates_config(self, tmp_path):
        """Test setting trunk updates the config."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(path_override=str(config_path))

        config.set_trunk("main")

        assert config.data.trunk == "main"

        # Check persisted
        persisted = json.loads(config_path.read_text())
        assert persisted["trunk"] == "main"

    def test_graphite_initialized_returns_false_without_trunk(self, tmp_path):
        """Test graphite_initialized returns False when trunk is not set."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(path_override=str(config_path))

        assert not config.graphite_initialized()

    def test_graphite_initialized_returns_true_with_trunk(self, tmp_path):
        """Test graphite_initialized returns True when trunk is set."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({"trunk": "main"}))

        config = RepoConfig.load(path_override=str(config_path))

        assert config.graphite_initialized()

    def test_get_is_github_integration_enabled_defaults_true(self, tmp_path):
        """Test GitHub integration is enabled by default."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(path_override=str(config_path))

        assert config.get_is_github_integration_enabled()

    def test_set_is_github_integration_enabled(self, tmp_path):
        """Test setting GitHub integration enabled flag."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(path_override=str(config_path))

        config.set_is_github_integration_enabled(False)

        assert not config.get_is_github_integration_enabled()

        # Check persisted
        persisted = json.loads(config_path.read_text())
        assert persisted["isGithubIntegrationEnabled"] is False

    def test_get_repo_owner_from_config(self, tmp_path):
        """Test getting repo owner from config."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({"owner": "testowner"}))

        config = RepoConfig.load(path_override=str(config_path))

        assert config.get_repo_owner() == "testowner"

    def test_get_repo_name_from_config(self, tmp_path):
        """Test getting repo name from config."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({"name": "testrepo"}))

        config = RepoConfig.load(path_override=str(config_path))

        assert config.get_repo_name() == "testrepo"

    def test_get_repo_host_from_config(self, tmp_path):
        """Test getting repo host from config."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({"host": "github.com"}))

        config = RepoConfig.load(path_override=str(config_path))

        assert config.get_repo_host() == "github.com"

    def test_get_owner_and_name_from_https_url(self):
        """Test parsing HTTPS GitHub URL."""
        result = RepoConfig._get_owner_and_name_from_url(
            "https://github.com/owner/repo"
        )

        assert result["owner"] == "owner"
        assert result["name"] == "repo"
        assert result["hostname"] == "github.com"

    def test_get_owner_and_name_from_https_url_with_git(self):
        """Test parsing HTTPS GitHub URL with .git extension."""
        result = RepoConfig._get_owner_and_name_from_url(
            "https://github.com/owner/repo.git"
        )

        assert result["owner"] == "owner"
        assert result["name"] == "repo"
        assert result["hostname"] == "github.com"

    def test_get_owner_and_name_from_ssh_url(self):
        """Test parsing SSH GitHub URL."""
        result = RepoConfig._get_owner_and_name_from_url(
            "git@github.com:owner/repo.git"
        )

        assert result["owner"] == "owner"
        assert result["name"] == "repo"
        assert result["hostname"] == "github.com"

    def test_get_owner_and_name_from_ssh_protocol_url(self):
        """Test parsing SSH protocol GitHub URL."""
        result = RepoConfig._get_owner_and_name_from_url(
            "ssh://git@github.com/owner/repo.git"
        )

        assert result["owner"] == "owner"
        assert result["name"] == "repo"
        assert result["hostname"] == "github.com"

    def test_get_owner_and_name_from_git_ssh_url(self):
        """Test parsing git+ssh GitHub URL with proper protocol."""
        result = RepoConfig._get_owner_and_name_from_url(
            "git+ssh://git@github.com:owner/repo.git"
        )

        assert result["owner"] == "owner"
        assert result["name"] == "repo"
        assert result["hostname"] == "github.com"

    def test_get_owner_and_name_from_github_enterprise_url(self):
        """Test parsing GitHub Enterprise URL."""
        result = RepoConfig._get_owner_and_name_from_url(
            "https://ghe.mycompany.com/owner/repo.git"
        )

        assert result["owner"] == "owner"
        assert result["name"] == "repo"
        assert result["hostname"] == "ghe.mycompany.com"

    def test_get_owner_and_name_from_invalid_url(self):
        """Test parsing invalid URL returns None."""
        result = RepoConfig._get_owner_and_name_from_url("not-a-valid-url")

        assert result is None

    def test_get_repo_owner_raises_when_not_found_and_no_git(
        self, tmp_path, monkeypatch
    ):
        """Test getting repo owner raises error when not found and git fails."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(path_override=str(config_path))

        # Mock the _infer_repo_github_info to return None
        monkeypatch.setattr(config, "_infer_repo_github_info", lambda x: None)

        with pytest.raises(RepoInfoError):
            config.get_repo_owner()

    def test_get_repo_name_raises_when_not_found_and_no_git(
        self, tmp_path, monkeypatch
    ):
        """Test getting repo name raises error when not found and git fails."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(path_override=str(config_path))

        # Mock the _infer_repo_github_info to return None
        monkeypatch.setattr(config, "_infer_repo_github_info", lambda x: None)

        with pytest.raises(RepoInfoError):
            config.get_repo_name()

    def test_get_repo_host_raises_when_not_found_and_no_git(
        self, tmp_path, monkeypatch
    ):
        """Test getting repo host raises error when not found and git fails."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(path_override=str(config_path))

        # Mock the _infer_repo_github_info to return None
        monkeypatch.setattr(config, "_infer_repo_github_info", lambda x: None)

        with pytest.raises(RepoInfoError):
            config.get_repo_host()
