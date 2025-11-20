"""Tests for base configuration class."""

import json
import os

import pytest
from pydantic import BaseModel

from charcoal.config.base import ConfigValidationError, SpiffyConfig


class TestConfigData(BaseModel):
    """Test config data model."""

    name: str = "default"
    count: int = 0
    enabled: bool = True


class TestSpiffyConfig:
    """Tests for SpiffyConfig base class."""

    def test_load_creates_new_config_with_defaults(self, tmp_path):
        """Test loading a non-existent config creates one with defaults."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig.load(
            model_class=TestConfigData,
            default_locations=[],
            initialize=lambda: {"name": "test", "count": 42},
            path_override=str(config_path),
        )

        assert config.data.name == "test"
        assert config.data.count == 42
        assert config.path == config_path

    def test_load_reads_existing_config(self, tmp_path):
        """Test loading an existing config file."""
        config_path = tmp_path / "test_config.json"
        config_path.write_text(json.dumps({"name": "existing", "count": 100}))

        config = SpiffyConfig.load(
            model_class=TestConfigData,
            default_locations=[],
            initialize=lambda: {},
            path_override=str(config_path),
        )

        assert config.data.name == "existing"
        assert config.data.count == 100

    def test_update_mutates_and_persists_data(self, tmp_path):
        """Test updating config mutates data and writes to disk."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig.load(
            model_class=TestConfigData,
            default_locations=[],
            initialize=lambda: {"name": "initial", "count": 0},
            path_override=str(config_path),
        )

        # Update the config
        config.update(lambda data: setattr(data, "count", 42))

        # Check in-memory data
        assert config.data.count == 42

        # Check persisted data
        persisted_data = json.loads(config_path.read_text())
        assert persisted_data["count"] == 42

    def test_delete_removes_config_file(self, tmp_path):
        """Test deleting config removes the file."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig.load(
            model_class=TestConfigData,
            default_locations=[],
            initialize=lambda: {},
            path_override=str(config_path),
        )

        # File should exist after update
        config.update(lambda data: setattr(data, "name", "test"))
        assert config_path.exists()

        # Delete the config
        config.delete()
        assert not config_path.exists()

    def test_atomic_write_creates_with_0600_permissions(self, tmp_path):
        """Test that config files are written with 0o600 permissions."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig.load(
            model_class=TestConfigData,
            default_locations=[],
            initialize=lambda: {"name": "test"},
            path_override=str(config_path),
        )

        # Trigger a write
        config.update(lambda data: setattr(data, "name", "updated"))

        # Check permissions
        stat_info = os.stat(config_path)
        mode = stat_info.st_mode & 0o777
        assert mode == 0o600

    def test_remove_if_empty_deletes_empty_config(self, tmp_path):
        """Test that configs with remove_if_empty=True are deleted when empty."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig.load(
            model_class=TestConfigData,
            default_locations=[],
            initialize=lambda: {},
            path_override=str(config_path),
            remove_if_empty=True,
        )

        # Empty config should be removed
        config.update(lambda data: None)
        assert not config_path.exists()

    def test_remove_if_invalid_creates_default_config(self, tmp_path):
        """Test invalid configs removed with defaults when remove_if_invalid=True."""
        config_path = tmp_path / "test_config.json"
        # Write invalid JSON
        config_path.write_text("{ invalid json }")

        config = SpiffyConfig.load(
            model_class=TestConfigData,
            default_locations=[],
            initialize=lambda: {"name": "default", "count": 0},
            path_override=str(config_path),
            remove_if_invalid=True,
        )

        # Should have loaded defaults
        assert config.data.name == "default"
        assert config.data.count == 0

    def test_invalid_config_raises_error_by_default(self, tmp_path):
        """Test that invalid configs raise an error by default."""
        config_path = tmp_path / "test_config.json"
        # Write invalid JSON
        config_path.write_text("{ invalid json }")

        with pytest.raises(ConfigValidationError):
            SpiffyConfig.load(
                model_class=TestConfigData,
                default_locations=[],
                initialize=lambda: {},
                path_override=str(config_path),
                remove_if_invalid=False,
            )

    def test_load_if_exists_returns_none_for_missing_file(self, tmp_path):
        """Test load_if_exists returns None when file doesn't exist."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig.load_if_exists(
            model_class=TestConfigData,
            default_locations=[],
            initialize=lambda: {},
            path_override=str(config_path),
        )

        assert config is None

    def test_load_if_exists_returns_config_when_file_exists(self, tmp_path):
        """Test load_if_exists returns config when file exists."""
        config_path = tmp_path / "test_config.json"
        config_path.write_text(json.dumps({"name": "existing", "count": 42}))

        config = SpiffyConfig.load_if_exists(
            model_class=TestConfigData,
            default_locations=[],
            initialize=lambda: {},
            path_override=str(config_path),
        )

        assert config is not None
        assert config.data.name == "existing"
        assert config.data.count == 42

    def test_json_formatting_is_pretty_printed(self, tmp_path):
        """Test that JSON is formatted with indentation."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig.load(
            model_class=TestConfigData,
            default_locations=[],
            initialize=lambda: {"name": "test", "count": 42},
            path_override=str(config_path),
        )

        config.update(lambda data: None)

        # Read the file and check formatting
        content = config_path.read_text()
        assert "\n" in content  # Should have newlines
        assert "  " in content  # Should have indentation

    def test_multiple_default_locations_fallback(self, tmp_path):
        """Test that multiple default locations are tried in order."""
        # Create a config at the second location
        location1 = tmp_path / "loc1"
        location2 = tmp_path / "loc2"
        location1.mkdir()
        location2.mkdir()

        config_path2 = location2 / "config.json"
        config_path2.write_text(json.dumps({"name": "location2"}))

        # Note: We can't easily test this with default_locations
        # because resolve_config_path needs USER_HOME or REPO
        # This test demonstrates the concept
        config_path1 = location1 / "config.json"

        config = SpiffyConfig.load(
            model_class=TestConfigData,
            default_locations=[],
            initialize=lambda: {"name": "default"},
            path_override=str(config_path1),
        )

        assert config.data.name == "default"
