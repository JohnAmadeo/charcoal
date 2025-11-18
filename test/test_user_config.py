"""Tests for user configuration."""

import json

import pytest

from charcoal.config.user_config import (
    DEFAULT_GRAPHITE_API_SERVER,
    DEFAULT_GRAPHITE_APP_SERVER,
    load_user_config,
    load_user_config_if_exists,
)


class TestUserConfig:
    """Tests for UserConfig."""

    def test_load_empty_config(self, tmp_path):
        """Test loading an empty user config."""
        config_path = tmp_path / ".graphite_user_config"

        config = load_user_config(str(config_path))

        assert config.data.editor is None
        assert config.data.pager is None
        assert config.data.tips is None

    def test_load_existing_config(self, tmp_path):
        """Test loading an existing user config."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({
            "editor": "nano",
            "pager": "more",
            "branchPrefix": "feat/",
            "tips": False
        }))

        config = load_user_config(str(config_path))

        assert config.data.editor == "nano"
        assert config.data.pager == "more"
        assert config.data.branch_prefix == "feat/"
        assert config.data.tips is False

    def test_get_editor_from_config(self, tmp_path):
        """Test getting editor from config."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"editor": "emacs"}))

        config = load_user_config(str(config_path))

        assert config.get_editor() == "emacs"

    def test_get_editor_fallback_to_vi(self, tmp_path, monkeypatch):
        """Test that editor falls back to vi when nothing is set."""
        config_path = tmp_path / ".graphite_user_config"

        # Clear all environment variables
        monkeypatch.delenv("GT_EDITOR", raising=False)
        monkeypatch.delenv("TEST_GT_EDITOR", raising=False)
        monkeypatch.delenv("GIT_EDITOR", raising=False)
        monkeypatch.delenv("EDITOR", raising=False)

        config = load_user_config(str(config_path))

        # Mock git config to return nothing
        config._get_git_editor = lambda: None

        assert config.get_editor() == "vi"

    def test_get_editor_from_environment(self, tmp_path, monkeypatch):
        """Test that GT_EDITOR environment variable overrides config."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"editor": "nano"}))

        monkeypatch.setenv("GT_EDITOR", "vim")

        config = load_user_config(str(config_path))

        assert config.get_editor() == "vim"

    def test_get_pager_from_config(self, tmp_path):
        """Test getting pager from config."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"pager": "more"}))

        config = load_user_config(str(config_path))

        assert config.get_pager() == "more"

    def test_get_pager_empty_string_returns_none(self, tmp_path):
        """Test that empty string pager returns None."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"pager": ""}))

        config = load_user_config(str(config_path))

        assert config.get_pager() is None

    def test_get_api_server_url_default(self, tmp_path):
        """Test getting default API server URL."""
        config_path = tmp_path / ".graphite_user_config"

        config = load_user_config(str(config_path))

        assert config.get_api_server_url() == DEFAULT_GRAPHITE_API_SERVER

    def test_get_api_server_url_with_profile(self, tmp_path):
        """Test getting API server URL with profile."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({
            "alternativeProfiles": [
                {
                    "name": "default",
                    "hostPrefix": "staging"
                }
            ]
        }))

        config = load_user_config(str(config_path))

        assert config.get_api_server_url() == "https://api.staging.graphite.dev/v1"

    def test_get_api_server_url_local_server(self, tmp_path):
        """Test getting API server URL for local development."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({
            "connectCliToLocalServer": True
        }))

        config = load_user_config(str(config_path))

        assert config.get_api_server_url() == "https://localhost:8000/v1"

    def test_get_app_server_url_default(self, tmp_path):
        """Test getting default app server URL."""
        config_path = tmp_path / ".graphite_user_config"

        config = load_user_config(str(config_path))

        assert config.get_app_server_url() == DEFAULT_GRAPHITE_APP_SERVER

    def test_get_app_server_url_with_profile(self, tmp_path):
        """Test getting app server URL with profile."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({
            "alternativeProfiles": [
                {
                    "name": "default",
                    "hostPrefix": "staging"
                }
            ]
        }))

        config = load_user_config(str(config_path))

        assert config.get_app_server_url() == "https://app.staging.graphite.dev"

    def test_get_default_profile_from_environment(self, tmp_path, monkeypatch):
        """Test getting profile from GRAPHITE_PROFILE environment variable."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({
            "alternativeProfiles": [
                {
                    "name": "dev",
                    "hostPrefix": "dev"
                },
                {
                    "name": "prod",
                    "hostPrefix": "prod"
                }
            ]
        }))

        monkeypatch.setenv("GRAPHITE_PROFILE", "dev")

        config = load_user_config(str(config_path))
        profile = config.get_default_profile()

        assert profile.name == "dev"
        assert profile.host_prefix == "dev"

    def test_get_default_profile_unknown_raises_error(self, tmp_path, monkeypatch):
        """Test that unknown profile raises error."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({
            "alternativeProfiles": []
        }))

        monkeypatch.setenv("GRAPHITE_PROFILE", "nonexistent")

        config = load_user_config(str(config_path))

        with pytest.raises(ValueError, match="Unknown profile"):
            config.get_default_profile()

    def test_branch_configuration(self, tmp_path):
        """Test branch configuration options."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({
            "branchPrefix": "feature/",
            "branchDate": True,
            "branchReplacement": "-"
        }))

        config = load_user_config(str(config_path))

        assert config.data.branch_prefix == "feature/"
        assert config.data.branch_date is True
        assert config.data.branch_replacement == "-"

    def test_gti_configs(self, tmp_path):
        """Test GTI configuration options."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({
            "gtiConfigs": [
                {"key": "setting1", "value": "value1"},
                {"key": "setting2", "value": "value2"}
            ]
        }))

        config = load_user_config(str(config_path))

        assert len(config.data.gti_configs) == 2
        assert config.data.gti_configs[0].key == "setting1"
        assert config.data.gti_configs[0].value == "value1"

    def test_load_if_exists_nonexistent(self, tmp_path):
        """Test load_if_exists returns None for nonexistent file."""
        config_path = tmp_path / ".graphite_user_config"

        config = load_user_config_if_exists(str(config_path))

        assert config is None

    def test_load_if_exists_existing(self, tmp_path):
        """Test load_if_exists returns config for existing file."""
        config_path = tmp_path / ".graphite_user_config"
        config_path.write_text(json.dumps({"editor": "vim"}))

        config = load_user_config_if_exists(str(config_path))

        assert config is not None
        assert config.data.editor == "vim"

    def test_update_user_config(self, tmp_path):
        """Test updating user config."""
        config_path = tmp_path / ".graphite_user_config"

        config = load_user_config(str(config_path))

        def mutator(data):
            data.editor = "code"
            data.tips = False

        config.update(mutator)

        # Reload and verify
        config2 = load_user_config(str(config_path))
        assert config2.data.editor == "code"
        assert config2.data.tips is False
