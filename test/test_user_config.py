"""Tests for user configuration."""

import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

from charcoal.config.user_config import (
    DEFAULT_GRAPHITE_API_SERVER,
    DEFAULT_GRAPHITE_APP_SERVER,
    Profile,
    UserConfigData,
    UserConfigHelpers,
    user_config_factory,
)


def test_user_config_data_model():
    """Test UserConfigData model initialization."""
    data = UserConfigData(
        branch_prefix="test",
        tips=True,
        editor="vim",
    )
    assert data.branch_prefix == "test"
    assert data.tips is True
    assert data.editor == "vim"


def test_user_config_data_with_alias():
    """Test UserConfigData with field aliases."""
    data = UserConfigData(**{
        "branchPrefix": "feature",
        "branchDate": True,
        "alternativeProfiles": [
            {"name": "staging", "hostPrefix": "staging"}
        ],
    })
    assert data.branch_prefix == "feature"
    assert data.branch_date is True
    assert len(data.alternative_profiles) == 1
    assert data.alternative_profiles[0].name == "staging"


def test_profile_model():
    """Test Profile model."""
    profile = Profile(name="dev", host_prefix="dev")
    assert profile.name == "dev"
    assert profile.host_prefix == "dev"


def test_get_editor_prefers_gt_editor_env():
    """Test that GT_EDITOR environment variable takes precedence."""
    data = UserConfigData(editor="nano")
    helpers = UserConfigHelpers(data)

    with patch.dict(os.environ, {"GT_EDITOR": "emacs"}):
        assert helpers.get_editor() == "emacs"


def test_get_editor_fallback_to_config():
    """Test fallback to configured editor."""
    data = UserConfigData(editor="vim")
    helpers = UserConfigHelpers(data)

    with patch.dict(os.environ, {}, clear=True):
        with patch("subprocess.run") as mock_run:
            mock_run.return_value.returncode = 1
            editor = helpers.get_editor()
            # Should fall back through various checks and default to 'vi'
            assert editor in ["vim", "vi"]


def test_get_editor_default_fallback():
    """Test default editor fallback."""
    data = UserConfigData()
    helpers = UserConfigHelpers(data)

    with patch.dict(os.environ, {}, clear=True):
        with patch("subprocess.run") as mock_run:
            mock_run.return_value.returncode = 1
            editor = helpers.get_editor()
            assert editor == "vi"


def test_get_pager_prefers_gt_pager_env():
    """Test that GT_PAGER environment variable takes precedence."""
    data = UserConfigData(pager="more")
    helpers = UserConfigHelpers(data)

    with patch.dict(os.environ, {"GT_PAGER": "less"}):
        pager = helpers.get_pager()
        assert pager == "less"


def test_get_pager_returns_none_for_empty_string():
    """Test that empty string pager returns None."""
    data = UserConfigData(pager="")
    helpers = UserConfigHelpers(data)

    with patch.dict(os.environ, {}, clear=True):
        pager = helpers.get_pager()
        assert pager is None


def test_get_pager_default_fallback():
    """Test default pager fallback."""
    data = UserConfigData()
    helpers = UserConfigHelpers(data)

    with patch.dict(os.environ, {}, clear=True):
        with patch("subprocess.run") as mock_run:
            mock_run.return_value.returncode = 1
            pager = helpers.get_pager()
            assert pager == "less"


def test_get_api_server_url_default():
    """Test default API server URL."""
    data = UserConfigData()
    helpers = UserConfigHelpers(data)

    url = helpers.get_api_server_url()
    assert url == DEFAULT_GRAPHITE_API_SERVER


def test_get_api_server_url_with_profile():
    """Test API server URL with alternative profile."""
    data = UserConfigData(
        alternative_profiles=[
            Profile(name="default", host_prefix="staging")
        ]
    )
    helpers = UserConfigHelpers(data)

    url = helpers.get_api_server_url()
    assert url == "https://api.staging.graphite.dev/v1"


def test_get_api_server_url_local():
    """Test local API server URL."""
    data = UserConfigData(connect_cli_to_local_server=True)
    helpers = UserConfigHelpers(data)

    url = helpers.get_api_server_url()
    assert url == "https://localhost:8000/v1"


def test_get_app_server_url_default():
    """Test default app server URL."""
    data = UserConfigData()
    helpers = UserConfigHelpers(data)

    url = helpers.get_app_server_url()
    assert url == DEFAULT_GRAPHITE_APP_SERVER


def test_get_app_server_url_with_profile():
    """Test app server URL with alternative profile."""
    data = UserConfigData(
        alternative_profiles=[
            Profile(name="default", host_prefix="production")
        ]
    )
    helpers = UserConfigHelpers(data)

    url = helpers.get_app_server_url()
    assert url == "https://app.production.graphite.dev"


def test_profile_selection_from_env():
    """Test profile selection from GRAPHITE_PROFILE environment variable."""
    data = UserConfigData(
        alternative_profiles=[
            Profile(name="dev", host_prefix="dev"),
            Profile(name="staging", host_prefix="staging"),
        ]
    )
    helpers = UserConfigHelpers(data)

    with patch.dict(os.environ, {"GRAPHITE_PROFILE": "staging"}):
        profile = helpers._get_default_profile()
        assert profile.name == "staging"
        assert profile.host_prefix == "staging"


def test_profile_selection_unknown_profile():
    """Test error when unknown profile is selected."""
    data = UserConfigData(
        alternative_profiles=[
            Profile(name="dev", host_prefix="dev"),
        ]
    )
    helpers = UserConfigHelpers(data)

    with patch.dict(os.environ, {"GRAPHITE_PROFILE": "unknown"}):
        with pytest.raises(ValueError, match="Unknown profile"):
            helpers._get_default_profile()


def test_user_config_factory_load():
    """Test loading user config through factory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config_path = os.path.join(tmpdir, ".graphite_user_config")

        # Load config (should create with defaults)
        config = user_config_factory.load(override_path=config_path)
        assert config.data.editor is None
        assert config.data.tips is None


def test_user_config_factory_update():
    """Test updating user config."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config_path = os.path.join(tmpdir, ".graphite_user_config")

        config = user_config_factory.load(override_path=config_path)
        config.update(lambda data: setattr(data, "editor", "vim"))

        # Reload and verify
        config2 = user_config_factory.load(override_path=config_path)
        assert config2.data.editor == "vim"
