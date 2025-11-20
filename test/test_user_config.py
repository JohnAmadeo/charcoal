"""Tests for user configuration."""

import json

from charcoal.config.user_config import (
    DEFAULT_GRAPHITE_API_SERVER,
    DEFAULT_GRAPHITE_APP_SERVER,
    UserConfig,
)


class TestUserConfig:
    """Tests for UserConfig."""

    def test_load_creates_empty_config_by_default(self, tmp_path):
        """Test loading creates an empty config with defaults."""
        config_path = tmp_path / ".graphite_user_config"

        config = UserConfig.load(path_override=str(config_path))

        assert config.data.editor is None
        assert config.data.pager is None
        assert config.data.tips is None

    def test_get_api_server_url_returns_default(self, tmp_path):
        """Test getting API server URL returns default."""
        config_path = tmp_path / ".graphite_user_config"
        config = UserConfig.load(path_override=str(config_path))

        assert config.get_api_server_url() == DEFAULT_GRAPHITE_API_SERVER

    def test_get_api_server_url_with_profile(self, tmp_path):
        """Test getting API server URL with a custom profile."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(
            json.dumps(
                {
                    "alternativeProfiles": [
                        {"name": "staging", "hostPrefix": "staging"}
                    ]
                }
            )
        )

        config = UserConfig.load(path_override=str(config_path))

        # Without GRAPHITE_PROFILE env var, should use default
        assert config.get_api_server_url() == DEFAULT_GRAPHITE_API_SERVER

    def test_get_api_server_url_with_local_server(self, tmp_path):
        """Test getting API server URL with local server enabled."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"connectCliToLocalServer": True}))

        config = UserConfig.load(path_override=str(config_path))

        assert config.get_api_server_url() == "https://localhost:8000/v1"

    def test_get_app_server_url_returns_default(self, tmp_path):
        """Test getting app server URL returns default."""
        config_path = tmp_path / ".graphite_user_config"
        config = UserConfig.load(path_override=str(config_path))

        assert config.get_app_server_url() == DEFAULT_GRAPHITE_APP_SERVER

    def test_get_editor_returns_vi_by_default(self, tmp_path, monkeypatch):
        """Test getting editor returns 'vi' as fallback."""
        config_path = tmp_path / ".graphite_user_config"
        config = UserConfig.load(path_override=str(config_path))

        # Clear environment variables
        monkeypatch.delenv("GT_EDITOR", raising=False)
        monkeypatch.delenv("TEST_GT_EDITOR", raising=False)
        monkeypatch.delenv("GIT_EDITOR", raising=False)
        monkeypatch.delenv("EDITOR", raising=False)

        assert config.get_editor() == "vi"

    def test_get_editor_respects_config(self, tmp_path, monkeypatch):
        """Test getting editor respects user config."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"editor": "nano"}))

        config = UserConfig.load(path_override=str(config_path))

        # Clear environment variables
        monkeypatch.delenv("GT_EDITOR", raising=False)
        monkeypatch.delenv("TEST_GT_EDITOR", raising=False)

        assert config.get_editor() == "nano"

    def test_get_editor_respects_gt_editor_env(self, tmp_path, monkeypatch):
        """Test getting editor respects GT_EDITOR environment variable."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"editor": "nano"}))

        config = UserConfig.load(path_override=str(config_path))

        # GT_EDITOR should override config
        monkeypatch.setenv("GT_EDITOR", "emacs")

        assert config.get_editor() == "emacs"

    def test_get_pager_returns_less_by_default(self, tmp_path, monkeypatch):
        """Test getting pager returns 'less' as fallback."""
        config_path = tmp_path / ".graphite_user_config"
        config = UserConfig.load(path_override=str(config_path))

        # Clear environment variables
        monkeypatch.delenv("GT_PAGER", raising=False)
        monkeypatch.delenv("TEST_GT_PAGER", raising=False)
        monkeypatch.delenv("GIT_PAGER", raising=False)
        monkeypatch.delenv("PAGER", raising=False)

        assert config.get_pager() == "less"

    def test_get_pager_respects_config(self, tmp_path, monkeypatch):
        """Test getting pager respects user config."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"pager": "more"}))

        config = UserConfig.load(path_override=str(config_path))

        # Clear environment variables
        monkeypatch.delenv("GT_PAGER", raising=False)
        monkeypatch.delenv("TEST_GT_PAGER", raising=False)

        assert config.get_pager() == "more"

    def test_get_pager_returns_none_for_empty_string(self, tmp_path, monkeypatch):
        """Test getting pager returns None when set to empty string (disabled)."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"pager": ""}))

        config = UserConfig.load(path_override=str(config_path))

        # Clear environment variables
        monkeypatch.delenv("GT_PAGER", raising=False)

        assert config.get_pager() is None

    def test_get_default_profile_returns_default(self, tmp_path):
        """Test getting default profile returns default."""
        config_path = tmp_path / ".graphite_user_config"
        config = UserConfig.load(path_override=str(config_path))

        profile = config.get_default_profile()
        assert profile.name == "default"
        assert profile.host_prefix == ""

    def test_get_default_profile_respects_env_var(self, tmp_path, monkeypatch):
        """Test getting default profile respects GRAPHITE_PROFILE env var."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(
            json.dumps(
                {
                    "alternativeProfiles": [
                        {"name": "staging", "hostPrefix": "staging"}
                    ]
                }
            )
        )

        config = UserConfig.load(path_override=str(config_path))

        monkeypatch.setenv("GRAPHITE_PROFILE", "staging")

        profile = config.get_default_profile()
        assert profile.name == "staging"
        assert profile.host_prefix == "staging"

    def test_update_modifies_config(self, tmp_path):
        """Test updating config modifies and persists data."""
        config_path = tmp_path / ".graphite_user_config"
        config = UserConfig.load(path_override=str(config_path))

        # Update the config
        config.update(lambda data: setattr(data, "editor", "vim"))

        # Check in-memory
        assert config.data.editor == "vim"

        # Check persisted
        persisted = json.loads(config_path.read_text())
        assert persisted["editor"] == "vim"

    def test_environment_variable_override(self, tmp_path, monkeypatch):
        """Test GRAPHITE_USER_CONFIG_PATH environment variable override."""
        custom_path = tmp_path / "custom_config.json"
        custom_path.write_text(json.dumps({"editor": "custom"}))

        monkeypatch.setenv("GRAPHITE_USER_CONFIG_PATH", str(custom_path))

        config = UserConfig.load()

        assert config.data.editor == "custom"
        assert config.path == custom_path
