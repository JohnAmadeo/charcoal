"""Tests for user configuration."""

import json

import pytest

from charcoal.config.user_config import Profile, UserConfig


def test_user_config_load_with_defaults(tmp_path):
    """Test that user config loads with empty defaults."""
    config_path = tmp_path / ".graphite_user_config"

    config = UserConfig.load(path_override=str(config_path))

    assert config.data.branch_prefix is None
    assert config.data.tips is None
    assert config.data.editor is None


def test_user_config_update_and_persist(tmp_path):
    """Test that user config updates and persists changes."""
    config_path = tmp_path / ".graphite_user_config"

    config = UserConfig.load(path_override=str(config_path))

    config.update(lambda data: setattr(data, "branch_prefix", "feature/"))
    config.update(lambda data: setattr(data, "tips", False))

    # Verify changes are persisted
    saved_data = json.loads(config_path.read_text())
    assert saved_data.get("branchPrefix") == "feature/"
    assert saved_data.get("tips") is False


def test_user_config_get_editor_fallback_chain(tmp_path, monkeypatch):
    """Test the editor fallback chain."""
    config_path = tmp_path / ".graphite_user_config"

    # Clear all editor-related env vars first
    monkeypatch.delenv("GT_EDITOR", raising=False)
    monkeypatch.delenv("EDITOR", raising=False)
    monkeypatch.delenv("GIT_EDITOR", raising=False)
    monkeypatch.delenv("TEST_GT_EDITOR", raising=False)

    # Test 1: GT_EDITOR takes priority
    monkeypatch.setenv("GT_EDITOR", "nano")
    config = UserConfig.load(path_override=str(config_path))
    assert config.get_editor() == "nano"

    # Test 2: Config value takes priority over env vars (except GT_EDITOR)
    monkeypatch.delenv("GT_EDITOR", raising=False)
    monkeypatch.setenv("EDITOR", "emacs")
    config.update(lambda data: setattr(data, "editor", "vim"))
    assert config.get_editor() == "vim"

    # Test 3: EDITOR env var as fallback
    config.update(lambda data: setattr(data, "editor", None))
    assert config.get_editor() == "emacs"

    # Test 4: Final fallback to 'vi'
    monkeypatch.delenv("EDITOR", raising=False)
    monkeypatch.delenv("GIT_EDITOR", raising=False)
    assert config.get_editor() == "vi"


def test_user_config_get_pager_fallback_chain(tmp_path, monkeypatch):
    """Test the pager fallback chain."""
    config_path = tmp_path / ".graphite_user_config"

    # Test 1: GT_PAGER takes priority
    monkeypatch.setenv("GT_PAGER", "more")
    config = UserConfig.load(path_override=str(config_path))
    assert config.get_pager() == "more"

    # Test 2: Empty string disables pager
    monkeypatch.setenv("GT_PAGER", "")
    assert config.get_pager() is None

    # Test 3: Config value takes priority over env vars (except GT_PAGER)
    monkeypatch.delenv("GT_PAGER", raising=False)
    monkeypatch.setenv("PAGER", "cat")
    config.update(lambda data: setattr(data, "pager", "less -R"))
    assert config.get_pager() == "less -R"

    # Test 4: PAGER env var as fallback
    config.update(lambda data: setattr(data, "pager", None))
    assert config.get_pager() == "cat"

    # Test 5: Final fallback to 'less'
    monkeypatch.delenv("PAGER", raising=False)
    monkeypatch.delenv("GIT_PAGER", raising=False)
    assert config.get_pager() == "less"


def test_user_config_get_api_server_url_default(tmp_path):
    """Test getting default API server URL."""
    config_path = tmp_path / ".graphite_user_config"
    config = UserConfig.load(path_override=str(config_path))

    assert config.get_api_server_url() == "https://api.graphite.dev/v1"


def test_user_config_get_api_server_url_with_profile(tmp_path):
    """Test getting API server URL with alternative profile."""
    config_path = tmp_path / ".graphite_user_config"
    config = UserConfig.load(path_override=str(config_path))

    # Set up alternative profiles
    config.update(
        lambda data: setattr(
            data,
            "alternative_profiles",
            [Profile(name="staging", hostPrefix="staging")],
        )
    )

    # Should use the default profile (no GRAPHITE_PROFILE set)
    assert config.get_api_server_url() == "https://api.graphite.dev/v1"


def test_user_config_get_api_server_url_local_server(tmp_path):
    """Test getting API server URL when local server is enabled."""
    config_path = tmp_path / ".graphite_user_config"
    config = UserConfig.load(path_override=str(config_path))

    config.update(lambda data: setattr(data, "connect_cli_to_local_server", True))

    assert config.get_api_server_url() == "https://localhost:8000/v1"


def test_user_config_get_app_server_url_default(tmp_path):
    """Test getting default app server URL."""
    config_path = tmp_path / ".graphite_user_config"
    config = UserConfig.load(path_override=str(config_path))

    assert config.get_app_server_url() == "https://app.graphite.dev"


def test_user_config_get_default_profile(tmp_path, monkeypatch):
    """Test getting the default profile."""
    config_path = tmp_path / ".graphite_user_config"

    # Clear GRAPHITE_PROFILE env var
    monkeypatch.delenv("GRAPHITE_PROFILE", raising=False)

    config = UserConfig.load(path_override=str(config_path))

    # Set up alternative profiles
    config.update(
        lambda data: setattr(
            data,
            "alternative_profiles",
            [
                Profile(name="default", hostPrefix="prod"),
                Profile(name="staging", hostPrefix="staging"),
            ],
        )
    )

    # Test 1: Should use 'default' profile
    profile = config.get_default_profile()
    assert profile.name == "default"
    assert profile.host_prefix == "prod"

    # Test 2: GRAPHITE_PROFILE env var selects specific profile
    monkeypatch.setenv("GRAPHITE_PROFILE", "staging")
    profile = config.get_default_profile()
    assert profile.name == "staging"
    assert profile.host_prefix == "staging"

    # Test 3: Unknown profile raises error
    monkeypatch.setenv("GRAPHITE_PROFILE", "unknown")
    with pytest.raises(ValueError, match="Unknown profile"):
        config.get_default_profile()


def test_user_config_load_if_exists(tmp_path):
    """Test load_if_exists method."""
    config_path = tmp_path / ".graphite_user_config"

    # Should return None when file doesn't exist
    config = UserConfig.load_if_exists(path_override=str(config_path))
    assert config is None

    # Create the file
    config_path.write_text(json.dumps({"editor": "nano"}))

    # Should return config when file exists
    config = UserConfig.load_if_exists(path_override=str(config_path))
    assert config is not None
    assert config.data.editor == "nano"


def test_user_config_field_aliases(tmp_path):
    """Test that field aliases work correctly for camelCase fields."""
    config_path = tmp_path / ".graphite_user_config"

    # Write config with camelCase keys
    config_path.write_text(
        json.dumps(
            {
                "branchPrefix": "feat/",
                "branchDate": True,
                "branchReplacement": "-",
                "restackCommitterDateIsAuthorDate": True,
                "submitIncludeCommitMessages": False,
                "connectCliToLocalServer": True,
            }
        )
    )

    config = UserConfig.load(path_override=str(config_path))

    assert config.data.branch_prefix == "feat/"
    assert config.data.branch_date is True
    assert config.data.branch_replacement == "-"
    assert config.data.restack_committer_date_is_author_date is True
    assert config.data.submit_include_commit_messages is False
    assert config.data.connect_cli_to_local_server is True
