"""Tests for repository configuration."""

import json
from unittest.mock import MagicMock, patch

import pytest

from charcoal.config.repo_config import RepoConfig


def test_repo_config_load_with_defaults(tmp_path):
    """Test that repo config loads with empty defaults."""
    config_path = tmp_path / ".graphite_repo_config"

    config = RepoConfig.load(path_override=str(config_path))

    assert config.data.host is None
    assert config.data.owner is None
    assert config.data.name is None
    assert config.data.trunk is None
    assert config.data.remote is None


def test_repo_config_update_and_persist(tmp_path):
    """Test that repo config updates and persists changes."""
    config_path = tmp_path / ".graphite_repo_config"

    config = RepoConfig.load(path_override=str(config_path))

    config.update(lambda data: setattr(data, "trunk", "main"))
    config.update(lambda data: setattr(data, "remote", "origin"))

    # Verify changes are persisted
    saved_data = json.loads(config_path.read_text())
    assert saved_data["trunk"] == "main"
    assert saved_data["remote"] == "origin"


def test_repo_config_set_remote(tmp_path):
    """Test set_remote helper method."""
    config_path = tmp_path / ".graphite_repo_config"
    config = RepoConfig.load(path_override=str(config_path))

    config.set_remote("upstream")

    assert config.data.remote == "upstream"
    assert config.get_remote() == "upstream"


def test_repo_config_get_remote_default(tmp_path):
    """Test get_remote returns 'origin' as default."""
    config_path = tmp_path / ".graphite_repo_config"
    config = RepoConfig.load(path_override=str(config_path))

    assert config.get_remote() == "origin"


def test_repo_config_set_trunk(tmp_path):
    """Test set_trunk helper method."""
    config_path = tmp_path / ".graphite_repo_config"
    config = RepoConfig.load(path_override=str(config_path))

    config.set_trunk("main")

    assert config.data.trunk == "main"


def test_repo_config_graphite_initialized(tmp_path):
    """Test graphite_initialized checks for trunk configuration."""
    config_path = tmp_path / ".graphite_repo_config"
    config = RepoConfig.load(path_override=str(config_path))

    # Not initialized without trunk
    assert config.graphite_initialized() is False

    # Initialized after setting trunk
    config.set_trunk("main")
    assert config.graphite_initialized() is True


def test_repo_config_github_integration_enabled(tmp_path):
    """Test GitHub integration enabled flag."""
    config_path = tmp_path / ".graphite_repo_config"
    config = RepoConfig.load(path_override=str(config_path))

    # Default is True
    assert config.get_is_github_integration_enabled() is True

    # Can be disabled
    config.set_is_github_integration_enabled(False)
    assert config.get_is_github_integration_enabled() is False

    # Can be re-enabled
    config.set_is_github_integration_enabled(True)
    assert config.get_is_github_integration_enabled() is True


def test_repo_config_get_repo_host_from_config(tmp_path):
    """Test get_repo_host returns configured value."""
    config_path = tmp_path / ".graphite_repo_config"
    config = RepoConfig.load(path_override=str(config_path))

    config.update(lambda data: setattr(data, "host", "github.com"))

    assert config.get_repo_host() == "github.com"


def test_repo_config_get_repo_owner_from_config(tmp_path):
    """Test get_repo_owner returns configured value."""
    config_path = tmp_path / ".graphite_repo_config"
    config = RepoConfig.load(path_override=str(config_path))

    config.update(lambda data: setattr(data, "owner", "danerwilliams"))

    assert config.get_repo_owner() == "danerwilliams"


def test_repo_config_get_repo_name_from_config(tmp_path):
    """Test get_repo_name returns configured value."""
    config_path = tmp_path / ".graphite_repo_config"
    config = RepoConfig.load(path_override=str(config_path))

    config.update(lambda data: setattr(data, "name", "charcoal"))

    assert config.get_repo_name() == "charcoal"


def test_repo_config_parse_https_url():
    """Test parsing HTTPS git URLs."""
    url = "https://github.com/danerwilliams/charcoal"
    info = RepoConfig._parse_repo_url(url)

    assert info is not None
    assert info.host == "github.com"
    assert info.owner == "danerwilliams"
    assert info.name == "charcoal"


def test_repo_config_parse_https_url_with_git_extension():
    """Test parsing HTTPS git URLs with .git extension."""
    url = "https://github.com/danerwilliams/charcoal.git"
    info = RepoConfig._parse_repo_url(url)

    assert info is not None
    assert info.host == "github.com"
    assert info.owner == "danerwilliams"
    assert info.name == "charcoal"


def test_repo_config_parse_ssh_url():
    """Test parsing SSH git URLs."""
    url = "git@github.com:danerwilliams/charcoal.git"
    info = RepoConfig._parse_repo_url(url)

    assert info is not None
    assert info.host == "github.com"
    assert info.owner == "danerwilliams"
    assert info.name == "charcoal"


def test_repo_config_parse_ssh_url_with_protocol():
    """Test parsing SSH URLs with ssh:// protocol."""
    url = "ssh://git@github.com/danerwilliams/charcoal.git"
    info = RepoConfig._parse_repo_url(url)

    assert info is not None
    assert info.host == "github.com"
    assert info.owner == "danerwilliams"
    assert info.name == "charcoal"


def test_repo_config_parse_git_ssh_url():
    """Test parsing git+ssh URLs."""
    url = "git+ssh://git@github.com/danerwilliams/charcoal.git"
    info = RepoConfig._parse_repo_url(url)

    assert info is not None
    assert info.host == "github.com"
    assert info.owner == "danerwilliams"
    assert info.name == "charcoal"


def test_repo_config_parse_github_enterprise_url():
    """Test parsing GitHub Enterprise URLs."""
    url = "https://ghe.mycompany.com/team/project.git"
    info = RepoConfig._parse_repo_url(url)

    assert info is not None
    assert info.host == "ghe.mycompany.com"
    assert info.owner == "team"
    assert info.name == "project"


def test_repo_config_parse_invalid_url():
    """Test parsing invalid URLs returns None."""
    url = "not-a-valid-git-url"
    info = RepoConfig._parse_repo_url(url)

    assert info is None


@patch("subprocess.run")
def test_repo_config_infer_from_remote(mock_run, tmp_path):
    """Test inferring repo info from git remote."""
    config_path = tmp_path / ".graphite_repo_config"
    config = RepoConfig.load(path_override=str(config_path))

    # Mock git config command to return a URL
    mock_run.return_value = MagicMock(
        returncode=0, stdout="https://github.com/danerwilliams/charcoal.git\n"
    )

    # Should infer from remote
    assert config.get_repo_host() == "github.com"
    assert config.get_repo_owner() == "danerwilliams"
    assert config.get_repo_name() == "charcoal"

    # Verify git command was called correctly
    mock_run.assert_called_with(
        ["git", "config", "--get", "remote.origin.url"],
        capture_output=True,
        text=True,
        check=False,
    )


@patch("subprocess.run")
def test_repo_config_infer_fails_when_git_fails(mock_run, tmp_path):
    """Test that inference fails gracefully when git command fails."""
    config_path = tmp_path / ".graphite_repo_config"
    config = RepoConfig.load(path_override=str(config_path))

    # Mock git config command to fail
    mock_run.return_value = MagicMock(returncode=1, stdout="")

    # Should raise ValueError
    with pytest.raises(ValueError, match="Failed to get URL for remote"):
        config.get_repo_host()


def test_repo_config_load_if_exists(tmp_path):
    """Test load_if_exists method."""
    config_path = tmp_path / ".graphite_repo_config"

    # Should return None when file doesn't exist
    config = RepoConfig.load_if_exists(path_override=str(config_path))
    assert config is None

    # Create the file
    config_path.write_text(json.dumps({"trunk": "main"}))

    # Should return config when file exists
    config = RepoConfig.load_if_exists(path_override=str(config_path))
    assert config is not None
    assert config.data.trunk == "main"


def test_repo_config_field_aliases(tmp_path):
    """Test that field aliases work correctly for camelCase fields."""
    config_path = tmp_path / ".graphite_repo_config"

    # Write config with camelCase keys
    config_path.write_text(
        json.dumps(
            {
                "lastFetchedPRInfoMs": 1234567890,
                "isGithubIntegrationEnabled": False,
            }
        )
    )

    config = RepoConfig.load(path_override=str(config_path))

    assert config.data.last_fetched_pr_info_ms == 1234567890
    assert config.data.is_github_integration_enabled is False
