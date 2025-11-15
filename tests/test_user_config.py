"""Tests for user configuration."""


import pytest

from charcoal.config.user_config import UserConfig


@pytest.fixture
def temp_config_dir(tmp_path, monkeypatch):
    """Create a temporary directory for config files."""
    # Mock the home directory
    monkeypatch.setenv("HOME", str(tmp_path))
    return tmp_path


@pytest.fixture
def user_config_path(temp_config_dir):
    """Create a path for user config."""
    return temp_config_dir / ".graphite_user_config"


class TestUserConfigBasics:
    """Test basic user configuration operations."""

    def test_load_creates_default_config(self, user_config_path, monkeypatch):
        """Test that load() creates a new user config with defaults."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        UserConfig.file_path = user_config_path

        config = UserConfig.load()

        assert config.data.tips is True
        assert config.data.branchdate is False
        assert user_config_path.exists()

    def test_default_values_are_applied(self, user_config_path, monkeypatch):
        """Test that default values are properly applied."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        UserConfig.file_path = user_config_path

        config = UserConfig.load()

        assert config.should_show_tips() is True
        assert config.should_show_branchdate() is False


class TestUserConfigEditorAndPager:
    """Test editor and pager resolution."""

    def test_get_editor_from_config(self, user_config_path, monkeypatch):
        """Test getting editor from config."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        UserConfig.file_path = user_config_path

        config = UserConfig.load()
        config.update(editor="nano")

        assert config.get_editor() == "nano"

    def test_get_editor_from_env(self, user_config_path, monkeypatch):
        """Test getting editor from EDITOR environment variable."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        monkeypatch.setenv("EDITOR", "emacs")
        UserConfig.file_path = user_config_path

        config = UserConfig.load()

        assert config.get_editor() == "emacs"

    def test_get_editor_from_visual(self, user_config_path, monkeypatch):
        """Test getting editor from VISUAL environment variable."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        monkeypatch.delenv("EDITOR", raising=False)
        monkeypatch.setenv("VISUAL", "code")
        UserConfig.file_path = user_config_path

        config = UserConfig.load()

        assert config.get_editor() == "code"

    def test_get_editor_default(self, user_config_path, monkeypatch):
        """Test getting default editor when none configured."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        monkeypatch.delenv("EDITOR", raising=False)
        monkeypatch.delenv("VISUAL", raising=False)
        UserConfig.file_path = user_config_path

        config = UserConfig.load()

        assert config.get_editor() == "vi"

    def test_get_pager_from_config(self, user_config_path, monkeypatch):
        """Test getting pager from config."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        UserConfig.file_path = user_config_path

        config = UserConfig.load()
        config.update(pager="more")

        assert config.get_pager() == "more"

    def test_get_pager_from_env(self, user_config_path, monkeypatch):
        """Test getting pager from PAGER environment variable."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        monkeypatch.setenv("PAGER", "bat")
        UserConfig.file_path = user_config_path

        config = UserConfig.load()

        assert config.get_pager() == "bat"

    def test_get_pager_default(self, user_config_path, monkeypatch):
        """Test getting default pager when none configured."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        monkeypatch.delenv("PAGER", raising=False)
        UserConfig.file_path = user_config_path

        config = UserConfig.load()

        assert config.get_pager() == "less"


class TestUserConfigApiSettings:
    """Test API and webapp URL settings."""

    def test_get_default_api_server_url(self, user_config_path, monkeypatch):
        """Test getting default API server URL."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        UserConfig.file_path = user_config_path

        config = UserConfig.load()

        assert config.get_api_server_url() == "https://api.graphite.dev"

    def test_get_custom_api_server_url(self, user_config_path, monkeypatch):
        """Test getting custom API server URL."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        UserConfig.file_path = user_config_path

        config = UserConfig.load()
        config.update(api_server_url="https://api.example.com")

        assert config.get_api_server_url() == "https://api.example.com"

    def test_get_default_webapp_url(self, user_config_path, monkeypatch):
        """Test getting default webapp URL."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        UserConfig.file_path = user_config_path

        config = UserConfig.load()

        assert config.get_webapp_url() == "https://app.graphite.dev"

    def test_get_custom_webapp_url(self, user_config_path, monkeypatch):
        """Test getting custom webapp URL."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        UserConfig.file_path = user_config_path

        config = UserConfig.load()
        config.update(webapp_url="https://app.example.com")

        assert config.get_webapp_url() == "https://app.example.com"


class TestUserConfigFeatureFlags:
    """Test experimental feature flags."""

    def test_feature_disabled_by_default(self, user_config_path, monkeypatch):
        """Test that features are disabled by default."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        UserConfig.file_path = user_config_path

        config = UserConfig.load()

        assert config.is_feature_enabled("new_feature") is False

    def test_enable_feature(self, user_config_path, monkeypatch):
        """Test enabling a feature."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        UserConfig.file_path = user_config_path

        config = UserConfig.load()
        config.enable_feature("new_feature")

        assert config.is_feature_enabled("new_feature") is True

    def test_disable_feature(self, user_config_path, monkeypatch):
        """Test disabling a feature."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        UserConfig.file_path = user_config_path

        config = UserConfig.load()
        config.enable_feature("new_feature")
        config.disable_feature("new_feature")

        assert config.is_feature_enabled("new_feature") is False

    def test_feature_persists_across_loads(self, user_config_path, monkeypatch):
        """Test that feature flags persist across config loads."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        UserConfig.file_path = user_config_path

        config1 = UserConfig.load()
        config1.enable_feature("persistent_feature")

        # Reload config
        config2 = UserConfig.load()

        assert config2.is_feature_enabled("persistent_feature") is True


class TestUserConfigInteractiveMode:
    """Test interactive mode settings."""

    def test_interactive_mode_true_by_default(self, user_config_path, monkeypatch):
        """Test that interactive mode is enabled by default."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        UserConfig.file_path = user_config_path

        config = UserConfig.load()

        assert config.is_interactive_mode() is True

    def test_disable_interactive_mode(self, user_config_path, monkeypatch):
        """Test disabling interactive mode."""
        monkeypatch.setattr(
            "charcoal.config.user_config.get_user_config_path", lambda: user_config_path
        )
        UserConfig.file_path = user_config_path

        config = UserConfig.load()
        config.update(interactive_mode=False)

        assert config.is_interactive_mode() is False
