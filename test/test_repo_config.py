"""Tests for repository configuration."""

import json

from charcoal.config.repo_config import (
    load_repo_config,
    load_repo_config_if_exists,
)


class TestRepoConfig:
    """Tests for RepoConfig."""

    def test_load_empty_config(self, tmp_path):
        """Test loading an empty repo config."""
        config_path = tmp_path / ".graphite_repo_config"

        config = load_repo_config(str(config_path))

        assert config.data.trunk is None
        assert config.data.remote is None
        assert config.data.owner is None

    def test_load_existing_config(self, tmp_path):
        """Test loading an existing repo config."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({
            "trunk": "main",
            "remote": "origin",
            "owner": "testowner",
            "name": "testrepo"
        }))

        config = load_repo_config(str(config_path))

        assert config.data.trunk == "main"
        assert config.data.remote == "origin"
        assert config.data.owner == "testowner"
        assert config.data.name == "testrepo"

    def test_set_remote(self, tmp_path):
        """Test setting remote."""
        config_path = tmp_path / ".graphite_repo_config"

        config = load_repo_config(str(config_path))
        config.set_remote("upstream")

        assert config.data.remote == "upstream"

        # Verify persisted
        config2 = load_repo_config(str(config_path))
        assert config2.data.remote == "upstream"

    def test_get_remote_default(self, tmp_path):
        """Test getting remote defaults to 'origin'."""
        config_path = tmp_path / ".graphite_repo_config"

        config = load_repo_config(str(config_path))

        assert config.get_remote() == "origin"

    def test_get_remote_configured(self, tmp_path):
        """Test getting configured remote."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({"remote": "upstream"}))

        config = load_repo_config(str(config_path))

        assert config.get_remote() == "upstream"

    def test_set_trunk(self, tmp_path):
        """Test setting trunk."""
        config_path = tmp_path / ".graphite_repo_config"

        config = load_repo_config(str(config_path))
        config.set_trunk("main")

        assert config.data.trunk == "main"

        # Verify persisted
        config2 = load_repo_config(str(config_path))
        assert config2.data.trunk == "main"

    def test_graphite_initialized_false(self, tmp_path):
        """Test graphite_initialized returns False when trunk not set."""
        config_path = tmp_path / ".graphite_repo_config"

        config = load_repo_config(str(config_path))

        assert config.graphite_initialized() is False

    def test_graphite_initialized_true(self, tmp_path):
        """Test graphite_initialized returns True when trunk is set."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({"trunk": "main"}))

        config = load_repo_config(str(config_path))

        assert config.graphite_initialized() is True

    def test_set_is_github_integration_enabled(self, tmp_path):
        """Test setting GitHub integration enabled flag."""
        config_path = tmp_path / ".graphite_repo_config"

        config = load_repo_config(str(config_path))
        config.set_is_github_integration_enabled(False)

        assert config.data.is_github_integration_enabled is False

        # Verify persisted
        config2 = load_repo_config(str(config_path))
        assert config2.get_is_github_integration_enabled() is False

    def test_get_is_github_integration_enabled_default(self, tmp_path):
        """Test GitHub integration enabled defaults to True."""
        config_path = tmp_path / ".graphite_repo_config"

        config = load_repo_config(str(config_path))

        assert config.get_is_github_integration_enabled() is True

    def test_get_repo_owner_from_config(self, tmp_path):
        """Test getting repo owner from config."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({"owner": "myowner"}))

        config = load_repo_config(str(config_path))

        assert config.get_repo_owner() == "myowner"

    def test_get_repo_name_from_config(self, tmp_path):
        """Test getting repo name from config."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({"name": "myrepo"}))

        config = load_repo_config(str(config_path))

        assert config.get_repo_name() == "myrepo"

    def test_get_repo_host_from_config(self, tmp_path):
        """Test getting repo host from config."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({"host": "github.com"}))

        config = load_repo_config(str(config_path))

        assert config.get_repo_host() == "github.com"

    def test_parse_https_url(self, tmp_path):
        """Test parsing HTTPS GitHub URL."""
        config_path = tmp_path / ".graphite_repo_config"
        config = load_repo_config(str(config_path))

        info = config._get_owner_and_name_from_url(
            "https://github.com/owner/repo.git"
        )

        assert info is not None
        assert info.owner == "owner"
        assert info.name == "repo"
        assert info.host == "github.com"

    def test_parse_ssh_url(self, tmp_path):
        """Test parsing SSH GitHub URL."""
        config_path = tmp_path / ".graphite_repo_config"
        config = load_repo_config(str(config_path))

        info = config._get_owner_and_name_from_url(
            "git@github.com:owner/repo.git"
        )

        assert info is not None
        assert info.owner == "owner"
        assert info.name == "repo"
        assert info.host == "github.com"

    def test_parse_ssh_protocol_url(self, tmp_path):
        """Test parsing SSH protocol GitHub URL."""
        config_path = tmp_path / ".graphite_repo_config"
        config = load_repo_config(str(config_path))

        info = config._get_owner_and_name_from_url(
            "ssh://git@github.com/owner/repo.git"
        )

        assert info is not None
        assert info.owner == "owner"
        assert info.name == "repo"
        assert info.host == "github.com"

    def test_parse_url_without_git_extension(self, tmp_path):
        """Test parsing URL without .git extension."""
        config_path = tmp_path / ".graphite_repo_config"
        config = load_repo_config(str(config_path))

        info = config._get_owner_and_name_from_url(
            "https://github.com/owner/repo"
        )

        assert info is not None
        assert info.owner == "owner"
        assert info.name == "repo"

    def test_parse_github_enterprise_url(self, tmp_path):
        """Test parsing GitHub Enterprise URL."""
        config_path = tmp_path / ".graphite_repo_config"
        config = load_repo_config(str(config_path))

        info = config._get_owner_and_name_from_url(
            "https://github.company.com/owner/repo.git"
        )

        assert info is not None
        assert info.owner == "owner"
        assert info.name == "repo"
        assert info.host == "github.company.com"

    def test_parse_invalid_url_returns_none(self, tmp_path):
        """Test parsing invalid URL returns None."""
        config_path = tmp_path / ".graphite_repo_config"
        config = load_repo_config(str(config_path))

        info = config._get_owner_and_name_from_url("not a valid url")

        assert info is None

    def test_load_if_exists_nonexistent(self, tmp_path):
        """Test load_if_exists returns None for nonexistent file."""
        config_path = tmp_path / ".graphite_repo_config"

        config = load_repo_config_if_exists(str(config_path))

        assert config is None

    def test_load_if_exists_existing(self, tmp_path):
        """Test load_if_exists returns config for existing file."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({"trunk": "main"}))

        config = load_repo_config_if_exists(str(config_path))

        assert config is not None
        assert config.data.trunk == "main"

    def test_last_fetched_pr_info_ms(self, tmp_path):
        """Test last fetched PR info timestamp."""
        config_path = tmp_path / ".graphite_repo_config"
        config_path.write_text(json.dumps({
            "lastFetchedPRInfoMs": 1234567890
        }))

        config = load_repo_config(str(config_path))

        assert config.data.last_fetched_pr_info_ms == 1234567890
