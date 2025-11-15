"""Tests for repository configuration."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from charcoal.config.repo_config import RepoConfig


class TestRepoConfig:
    """Tests for RepoConfig."""

    def test_load_creates_default_repo_config(self, tmp_path: Path) -> None:
        """Test loading repo config with defaults."""
        config_path = tmp_path / ".graphite_repo_config"

        config = RepoConfig.load(override_path=str(config_path))

        assert config_path.exists()
        assert config.data.trunk is None  # All fields default to None

    def test_load_reads_existing_repo_config(self, tmp_path: Path) -> None:
        """Test loading existing repo config."""
        config_path = tmp_path / ".graphite_repo_config"
        config_data = {
            "trunk": "main",
            "remote": "upstream",
            "owner": "testowner",
            "name": "testrepo",
        }

        with open(config_path, "w") as f:
            json.dump(config_data, f)

        config = RepoConfig.load(override_path=str(config_path))

        assert config.data.trunk == "main"
        assert config.data.remote == "upstream"
        assert config.data.owner == "testowner"
        assert config.data.name == "testrepo"

    def test_set_trunk(self, tmp_path: Path) -> None:
        """Test setting trunk branch."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        config.set_trunk("main")

        assert config.data.trunk == "main"

        # Verify persistence
        with open(config_path) as f:
            data = json.load(f)
            assert data["trunk"] == "main"

    def test_set_remote(self, tmp_path: Path) -> None:
        """Test setting remote name."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        config.set_remote("upstream")

        assert config.data.remote == "upstream"

        # Verify persistence
        with open(config_path) as f:
            data = json.load(f)
            assert data["remote"] == "upstream"

    def test_set_is_github_integration_enabled(self, tmp_path: Path) -> None:
        """Test setting GitHub integration flag."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        config.set_is_github_integration_enabled(False)

        assert config.data.is_github_integration_enabled is False

        # Verify persistence
        with open(config_path) as f:
            data = json.load(f)
            assert data["isGithubIntegrationEnabled"] is False

    def test_get_remote_default(self, tmp_path: Path) -> None:
        """Test get_remote returns 'origin' by default."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        assert config.get_remote() == "origin"

    def test_get_remote_custom(self, tmp_path: Path) -> None:
        """Test get_remote returns custom value."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        config.set_remote("upstream")

        assert config.get_remote() == "upstream"

    def test_get_is_github_integration_enabled_default(self, tmp_path: Path) -> None:
        """Test get_is_github_integration_enabled returns True by default."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        assert config.get_is_github_integration_enabled() is True

    def test_graphite_initialized_false(self, tmp_path: Path) -> None:
        """Test graphite_initialized returns False when trunk not set."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        assert config.graphite_initialized() is False

    def test_graphite_initialized_true(self, tmp_path: Path) -> None:
        """Test graphite_initialized returns True when trunk is set."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        config.set_trunk("main")

        assert config.graphite_initialized() is True

    def test_parse_github_url_https(self) -> None:
        """Test parsing HTTPS GitHub URL."""
        url = "https://github.com/owner/repo"

        result = RepoConfig._parse_github_url(url)

        assert result is not None
        assert result.repo_owner == "owner"
        assert result.repo_name == "repo"
        assert result.repo_host == "github.com"

    def test_parse_github_url_https_with_git_suffix(self) -> None:
        """Test parsing HTTPS GitHub URL with .git suffix."""
        url = "https://github.com/owner/repo.git"

        result = RepoConfig._parse_github_url(url)

        assert result is not None
        assert result.repo_owner == "owner"
        assert result.repo_name == "repo"
        assert result.repo_host == "github.com"

    def test_parse_github_url_ssh(self) -> None:
        """Test parsing SSH GitHub URL."""
        url = "git@github.com:owner/repo.git"

        result = RepoConfig._parse_github_url(url)

        assert result is not None
        assert result.repo_owner == "owner"
        assert result.repo_name == "repo"
        assert result.repo_host == "github.com"

    def test_parse_github_url_ssh_with_protocol(self) -> None:
        """Test parsing SSH GitHub URL with ssh:// protocol."""
        url = "ssh://git@github.com/owner/repo.git"

        result = RepoConfig._parse_github_url(url)

        assert result is not None
        assert result.repo_owner == "owner"
        assert result.repo_name == "repo"
        assert result.repo_host == "github.com"

    def test_parse_github_url_git_ssh_protocol(self) -> None:
        """Test parsing GitHub URL with git+ssh:// protocol."""
        url = "git+ssh://git@github.com/owner/repo.git"

        result = RepoConfig._parse_github_url(url)

        assert result is not None
        assert result.repo_owner == "owner"
        assert result.repo_name == "repo"
        assert result.repo_host == "github.com"

    def test_parse_github_url_github_enterprise(self) -> None:
        """Test parsing GitHub Enterprise URL."""
        url = "https://ghe.mycompany.com/owner/repo"

        result = RepoConfig._parse_github_url(url)

        assert result is not None
        assert result.repo_owner == "owner"
        assert result.repo_name == "repo"
        assert result.repo_host == "ghe.mycompany.com"

    def test_parse_github_url_invalid(self) -> None:
        """Test parsing invalid GitHub URL."""
        url = "not-a-valid-url"

        result = RepoConfig._parse_github_url(url)

        assert result is None

    def test_get_repo_owner_from_config(self, tmp_path: Path) -> None:
        """Test get_repo_owner returns value from config."""
        config_path = tmp_path / ".graphite_repo_config"
        config_data = {"owner": "configowner"}

        with open(config_path, "w") as f:
            json.dump(config_data, f)

        config = RepoConfig.load(override_path=str(config_path))

        assert config.get_repo_owner() == "configowner"

    def test_get_repo_owner_inferred(self, tmp_path: Path) -> None:
        """Test get_repo_owner infers from git remote."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="https://github.com/inferredowner/repo\n",
                returncode=0,
            )

            assert config.get_repo_owner() == "inferredowner"

    def test_get_repo_name_from_config(self, tmp_path: Path) -> None:
        """Test get_repo_name returns value from config."""
        config_path = tmp_path / ".graphite_repo_config"
        config_data = {"name": "configrepo"}

        with open(config_path, "w") as f:
            json.dump(config_data, f)

        config = RepoConfig.load(override_path=str(config_path))

        assert config.get_repo_name() == "configrepo"

    def test_get_repo_name_inferred(self, tmp_path: Path) -> None:
        """Test get_repo_name infers from git remote."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="https://github.com/owner/inferredrepo\n",
                returncode=0,
            )

            assert config.get_repo_name() == "inferredrepo"

    def test_get_repo_host_from_config(self, tmp_path: Path) -> None:
        """Test get_repo_host returns value from config."""
        config_path = tmp_path / ".graphite_repo_config"
        config_data = {"host": "custom.github.com"}

        with open(config_path, "w") as f:
            json.dump(config_data, f)

        config = RepoConfig.load(override_path=str(config_path))

        assert config.get_repo_host() == "custom.github.com"

    def test_get_repo_host_inferred(self, tmp_path: Path) -> None:
        """Test get_repo_host infers from git remote."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="https://github.com/owner/repo\n",
                returncode=0,
            )

            assert config.get_repo_host() == "github.com"

    def test_get_repo_info_fails_when_git_fails(self, tmp_path: Path) -> None:
        """Test get_repo_* raises when git command fails."""
        config_path = tmp_path / ".graphite_repo_config"
        config = RepoConfig.load(override_path=str(config_path))

        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = Exception("git failed")

            with pytest.raises(ValueError, match="Failed to infer repo info"):
                config.get_repo_owner()

    def test_load_if_exists_returns_none(self, tmp_path: Path) -> None:
        """Test load_if_exists returns None when file doesn't exist."""
        config_path = tmp_path / ".graphite_repo_config"

        config = RepoConfig.load_if_exists(override_path=str(config_path))

        assert config is None

    def test_load_if_exists_returns_config(self, tmp_path: Path) -> None:
        """Test load_if_exists returns config when file exists."""
        config_path = tmp_path / ".graphite_repo_config"
        config_data = {"trunk": "main"}

        with open(config_path, "w") as f:
            json.dump(config_data, f)

        config = RepoConfig.load_if_exists(override_path=str(config_path))

        assert config is not None
        assert config.data.trunk == "main"
