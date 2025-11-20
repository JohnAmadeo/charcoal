"""Tests for user configuration."""

import json
import os

import pytest

from charcoal.config.user_config import UserConfig


class TestUserConfigBasics:
    """Test basic UserConfig functionality."""

    def test_load_creates_empty_config(self, tmp_path):
        """Test that load creates an empty config if it doesn't exist."""
        config_path = tmp_path / ".graphite_user_config"

        config = UserConfig.load(override_path=str(config_path))

        assert config.data.editor is None
        assert config.data.pager is None
        assert config.data.tips is None

    def test_load_reads_existing_config(self, tmp_path):
        """Test that load reads an existing user config."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(
            json.dumps(
                {
                    "editor": "vim",
                    "pager": "less -R",
                    "branchPrefix": "feature/",
                    "tips": False,
                }
            )
        )

        config = UserConfig.load(override_path=str(config_path))

        assert config.data.editor == "vim"
        assert config.data.pager == "less -R"
        assert config.data.branch_prefix == "feature/"
        assert config.data.tips is False

    def test_update_persists_changes(self, tmp_path):
        """Test that updates are persisted."""
        config_path = tmp_path / ".graphite_user_config"

        config = UserConfig.load(override_path=str(config_path))
        config.update(lambda data: setattr(data, "editor", "emacs"))

        # Verify in memory
        assert config.data.editor == "emacs"

        # Verify on disk
        saved_data = json.loads(config_path.read_text())
        assert saved_data["editor"] == "emacs"


class TestUserConfigEditor:
    """Test editor selection logic."""

    def test_get_editor_returns_gt_editor_env_var(self, tmp_path, monkeypatch):
        """Test that GT_EDITOR env var takes precedence."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"editor": "nano"}))

        monkeypatch.setenv("GT_EDITOR", "vim")
        config = UserConfig.load(override_path=str(config_path))

        assert config.get_editor() == "vim"

    def test_get_editor_returns_config_value(self, tmp_path, monkeypatch):
        """Test that config editor is used if no env var."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"editor": "emacs"}))

        # Clear editor env vars
        monkeypatch.delenv("GT_EDITOR", raising=False)
        monkeypatch.delenv("EDITOR", raising=False)

        config = UserConfig.load(override_path=str(config_path))
        assert config.get_editor() == "emacs"

    def test_get_editor_returns_editor_env_var(self, tmp_path, monkeypatch):
        """Test that EDITOR env var is used as fallback."""
        config_path = tmp_path / ".graphite_user_config"

        monkeypatch.delenv("GT_EDITOR", raising=False)
        monkeypatch.setenv("EDITOR", "nano")

        config = UserConfig.load(override_path=str(config_path))
        assert config.get_editor() == "nano"

    def test_get_editor_defaults_to_vi(self, tmp_path, monkeypatch):
        """Test that vi is the ultimate default."""
        config_path = tmp_path / ".graphite_user_config"

        # Clear all editor env vars
        monkeypatch.delenv("GT_EDITOR", raising=False)
        monkeypatch.delenv("TEST_GT_EDITOR", raising=False)
        monkeypatch.delenv("EDITOR", raising=False)

        config = UserConfig.load(override_path=str(config_path))
        assert config.get_editor() == "vi"


class TestUserConfigPager:
    """Test pager selection logic."""

    def test_get_pager_returns_gt_pager_env_var(self, tmp_path, monkeypatch):
        """Test that GT_PAGER env var takes precedence."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"pager": "more"}))

        monkeypatch.setenv("GT_PAGER", "less -R")
        config = UserConfig.load(override_path=str(config_path))

        assert config.get_pager() == "less -R"

    def test_get_pager_returns_config_value(self, tmp_path, monkeypatch):
        """Test that config pager is used if no env var."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"pager": "bat"}))

        monkeypatch.delenv("GT_PAGER", raising=False)
        monkeypatch.delenv("PAGER", raising=False)

        config = UserConfig.load(override_path=str(config_path))
        assert config.get_pager() == "bat"

    def test_get_pager_returns_none_for_empty_string(self, tmp_path, monkeypatch):
        """Test that empty string pager means disabled."""
        config_path = tmp_path / ".graphite_user_config"

        monkeypatch.setenv("GT_PAGER", "")
        config = UserConfig.load(override_path=str(config_path))

        assert config.get_pager() is None

    def test_get_pager_defaults_to_less(self, tmp_path, monkeypatch):
        """Test that less is the ultimate default."""
        config_path = tmp_path / ".graphite_user_config"

        monkeypatch.delenv("GT_PAGER", raising=False)
        monkeypatch.delenv("TEST_GT_PAGER", raising=False)
        monkeypatch.delenv("PAGER", raising=False)

        config = UserConfig.load(override_path=str(config_path))
        assert config.get_pager() == "less"


class TestUserConfigProfiles:
    """Test profile management."""

    def test_get_default_profile_returns_empty_when_no_env_var(self, tmp_path, monkeypatch):
        """Test that default profile has empty name and host_prefix."""
        config_path = tmp_path / ".graphite_user_config"

        monkeypatch.delenv("GRAPHITE_PROFILE", raising=False)
        config = UserConfig.load(override_path=str(config_path))

        profile = config.get_default_profile()
        assert profile.name == ""
        assert profile.host_prefix == ""

    def test_get_default_profile_returns_alternative_profile(self, tmp_path, monkeypatch):
        """Test that alternative profiles are selected by env var."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(
            json.dumps(
                {
                    "alternativeProfiles": [
                        {"name": "staging", "hostPrefix": "staging"},
                        {"name": "dev", "hostPrefix": "dev"},
                    ]
                }
            )
        )

        monkeypatch.setenv("GRAPHITE_PROFILE", "staging")
        config = UserConfig.load(override_path=str(config_path))

        profile = config.get_default_profile()
        assert profile.name == "staging"
        assert profile.host_prefix == "staging"

    def test_get_default_profile_raises_for_unknown_profile(self, tmp_path, monkeypatch):
        """Test that unknown profile raises ValueError."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"alternativeProfiles": []}))

        monkeypatch.setenv("GRAPHITE_PROFILE", "unknown")
        config = UserConfig.load(override_path=str(config_path))

        with pytest.raises(ValueError, match="Unknown profile: unknown"):
            config.get_default_profile()


class TestUserConfigServerUrls:
    """Test server URL generation."""

    def test_get_api_server_url_default(self, tmp_path, monkeypatch):
        """Test default API server URL."""
        config_path = tmp_path / ".graphite_user_config"

        monkeypatch.delenv("GRAPHITE_PROFILE", raising=False)
        config = UserConfig.load(override_path=str(config_path))

        assert config.get_api_server_url() == "https://api.graphite.dev/v1"

    def test_get_api_server_url_with_host_prefix(self, tmp_path, monkeypatch):
        """Test API server URL with host prefix."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"hostPrefix": "staging"}))

        monkeypatch.delenv("GRAPHITE_PROFILE", raising=False)
        config = UserConfig.load(override_path=str(config_path))

        assert config.get_api_server_url() == "https://api.staging.graphite.dev/v1"

    def test_get_api_server_url_localhost(self, tmp_path, monkeypatch):
        """Test API server URL for local development."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"connectCliToLocalServer": True}))

        config = UserConfig.load(override_path=str(config_path))
        url = config.get_api_server_url()

        assert url == "https://localhost:8000/v1"
        assert os.environ.get("NODE_TLS_REJECT_UNAUTHORIZED") == "0"

    def test_get_app_server_url_default(self, tmp_path, monkeypatch):
        """Test default app server URL."""
        config_path = tmp_path / ".graphite_user_config"

        monkeypatch.delenv("GRAPHITE_PROFILE", raising=False)
        config = UserConfig.load(override_path=str(config_path))

        assert config.get_app_server_url() == "https://app.graphite.dev"

    def test_get_app_server_url_with_host_prefix(self, tmp_path, monkeypatch):
        """Test app server URL with host prefix."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"hostPrefix": "staging"}))

        monkeypatch.delenv("GRAPHITE_PROFILE", raising=False)
        config = UserConfig.load(override_path=str(config_path))

        assert config.get_app_server_url() == "https://app.staging.graphite.dev"


class TestUserConfigEnvironmentOverride:
    """Test environment variable overrides."""

    def test_load_respects_graphite_user_config_path(self, tmp_path, monkeypatch):
        """Test that GRAPHITE_USER_CONFIG_PATH is respected."""
        custom_path = tmp_path / "custom_config.json"
        custom_path.write_text(json.dumps({"editor": "custom-editor"}))

        monkeypatch.setenv("GRAPHITE_USER_CONFIG_PATH", str(custom_path))
        config = UserConfig.load()

        assert config.data.editor == "custom-editor"
