"""Tests for user configuration."""

import json
import os
from pathlib import Path
from unittest.mock import patch

import pytest

from charcoal.config.user_config import UserConfig


class TestUserConfig:
    """Tests for UserConfig."""

    def test_load_creates_default_user_config(self, tmp_path: Path) -> None:
        """Test loading user config with defaults."""
        config_path = tmp_path / ".graphite_user_config"

        config = UserConfig.load(override_path=str(config_path))

        assert config_path.exists()
        assert config.data.tips is None  # All fields default to None

    def test_load_reads_existing_user_config(self, tmp_path: Path) -> None:
        """Test loading existing user config."""
        config_path = tmp_path / ".graphite_user_config"
        config_data = {
            "branchPrefix": "feature/",
            "tips": False,
            "editor": "vim",
        }

        with open(config_path, "w") as f:
            json.dump(config_data, f)

        config = UserConfig.load(override_path=str(config_path))

        assert config.data.branch_prefix == "feature/"
        assert config.data.tips is False
        assert config.data.editor == "vim"

    def test_update_user_config(self, tmp_path: Path) -> None:
        """Test updating user config."""
        config_path = tmp_path / ".graphite_user_config"

        config = UserConfig.load(override_path=str(config_path))

        config.update(lambda data: setattr(data, "tips", False))
        config.update(lambda data: setattr(data, "editor", "nano"))

        assert config.data.tips is False
        assert config.data.editor == "nano"

        # Verify persistence
        with open(config_path) as f:
            data = json.load(f)
            assert data["tips"] is False
            assert data["editor"] == "nano"

    def test_get_editor_priority_order(self, tmp_path: Path) -> None:
        """Test editor resolution priority order."""
        config_path = tmp_path / ".graphite_user_config"
        config = UserConfig.load(override_path=str(config_path))

        # Default fallback
        with patch.dict(os.environ, {}, clear=True):
            assert config.get_editor() == "vi"

        # Config setting
        config.update(lambda data: setattr(data, "editor", "emacs"))
        with patch.dict(os.environ, {}, clear=True):
            assert config.get_editor() == "emacs"

        # Environment variable overrides config
        with patch.dict(os.environ, {"GT_EDITOR": "nano"}):
            assert config.get_editor() == "nano"

    def test_get_pager_priority_order(self, tmp_path: Path) -> None:
        """Test pager resolution priority order."""
        config_path = tmp_path / ".graphite_user_config"
        config = UserConfig.load(override_path=str(config_path))

        # Default fallback
        with patch.dict(os.environ, {}, clear=True):
            assert config.get_pager() == "less"

        # Config setting
        config.update(lambda data: setattr(data, "pager", "more"))
        with patch.dict(os.environ, {}, clear=True):
            assert config.get_pager() == "more"

        # Environment variable overrides config
        with patch.dict(os.environ, {"GT_PAGER": "cat"}):
            assert config.get_pager() == "cat"

        # Empty string means no pager
        with patch.dict(os.environ, {"GT_PAGER": ""}):
            assert config.get_pager() is None

    def test_get_api_server_url_default(self, tmp_path: Path) -> None:
        """Test API server URL with defaults."""
        config_path = tmp_path / ".graphite_user_config"
        config = UserConfig.load(override_path=str(config_path))

        assert config.get_api_server_url() == "https://api.graphite.dev/v1"

    def test_get_api_server_url_local_server(self, tmp_path: Path) -> None:
        """Test API server URL with local server enabled."""
        config_path = tmp_path / ".graphite_user_config"
        config_data = {"connectCliToLocalServer": True}

        with open(config_path, "w") as f:
            json.dump(config_data, f)

        config = UserConfig.load(override_path=str(config_path))

        assert config.get_api_server_url() == "https://localhost:8000/v1"

    def test_get_api_server_url_with_profile(self, tmp_path: Path) -> None:
        """Test API server URL with alternative profile."""
        config_path = tmp_path / ".graphite_user_config"
        config_data = {
            "alternativeProfiles": [
                {"name": "default", "hostPrefix": "dev"},
            ]
        }

        with open(config_path, "w") as f:
            json.dump(config_data, f)

        config = UserConfig.load(override_path=str(config_path))

        assert config.get_api_server_url() == "https://api.dev.graphite.dev/v1"

    def test_get_api_server_url_with_env_profile(self, tmp_path: Path) -> None:
        """Test API server URL with environment profile."""
        config_path = tmp_path / ".graphite_user_config"
        config_data = {
            "alternativeProfiles": [
                {"name": "staging", "hostPrefix": "staging"},
            ]
        }

        with open(config_path, "w") as f:
            json.dump(config_data, f)

        config = UserConfig.load(override_path=str(config_path))

        with patch.dict(os.environ, {"GRAPHITE_PROFILE": "staging"}):
            assert config.get_api_server_url() == "https://api.staging.graphite.dev/v1"

    def test_get_api_server_url_unknown_profile_raises(self, tmp_path: Path) -> None:
        """Test that unknown profile raises ValueError."""
        config_path = tmp_path / ".graphite_user_config"
        config = UserConfig.load(override_path=str(config_path))

        with patch.dict(os.environ, {"GRAPHITE_PROFILE": "unknown"}):
            with pytest.raises(ValueError, match="Unknown profile: unknown"):
                config.get_api_server_url()

    def test_get_app_server_url_default(self, tmp_path: Path) -> None:
        """Test app server URL with defaults."""
        config_path = tmp_path / ".graphite_user_config"
        config = UserConfig.load(override_path=str(config_path))

        assert config.get_app_server_url() == "https://app.graphite.dev"

    def test_get_app_server_url_with_profile(self, tmp_path: Path) -> None:
        """Test app server URL with alternative profile."""
        config_path = tmp_path / ".graphite_user_config"
        config_data = {
            "alternativeProfiles": [
                {"name": "default", "hostPrefix": "dev"},
            ]
        }

        with open(config_path, "w") as f:
            json.dump(config_data, f)

        config = UserConfig.load(override_path=str(config_path))

        assert config.get_app_server_url() == "https://app.dev.graphite.dev"

    def test_load_if_exists_returns_none(self, tmp_path: Path) -> None:
        """Test load_if_exists returns None when file doesn't exist."""
        config_path = tmp_path / ".graphite_user_config"

        config = UserConfig.load_if_exists(override_path=str(config_path))

        assert config is None

    def test_load_if_exists_returns_config(self, tmp_path: Path) -> None:
        """Test load_if_exists returns config when file exists."""
        config_path = tmp_path / ".graphite_user_config"
        config_data = {"editor": "vim"}

        with open(config_path, "w") as f:
            json.dump(config_data, f)

        config = UserConfig.load_if_exists(override_path=str(config_path))

        assert config is not None
        assert config.data.editor == "vim"

    def test_branch_replacement_field(self, tmp_path: Path) -> None:
        """Test branch_replacement field with literal values."""
        config_path = tmp_path / ".graphite_user_config"
        config_data = {"branchReplacement": "_"}

        with open(config_path, "w") as f:
            json.dump(config_data, f)

        config = UserConfig.load(override_path=str(config_path))

        assert config.data.branch_replacement == "_"

    def test_alternative_profiles_field(self, tmp_path: Path) -> None:
        """Test alternative_profiles field."""
        config_path = tmp_path / ".graphite_user_config"
        config_data = {
            "alternativeProfiles": [
                {"name": "prod", "hostPrefix": ""},
                {"name": "dev", "hostPrefix": "dev"},
            ]
        }

        with open(config_path, "w") as f:
            json.dump(config_data, f)

        config = UserConfig.load(override_path=str(config_path))

        assert len(config.data.alternative_profiles) == 2
        assert config.data.alternative_profiles[0].name == "prod"
        assert config.data.alternative_profiles[1].host_prefix == "dev"

    def test_gti_configs_field(self, tmp_path: Path) -> None:
        """Test gti_configs field."""
        config_path = tmp_path / ".graphite_user_config"
        config_data = {
            "gtiConfigs": [
                {"key": "some.setting", "value": "some_value"},
            ]
        }

        with open(config_path, "w") as f:
            json.dump(config_data, f)

        config = UserConfig.load(override_path=str(config_path))

        assert len(config.data.gti_configs) == 1
        assert config.data.gti_configs[0].key == "some.setting"
        assert config.data.gti_configs[0].value == "some_value"
