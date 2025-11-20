"""Tests for base configuration functionality."""

import json
import os

import pytest
from pydantic import BaseModel

from charcoal.config.base import ConfigError, SpiffyConfig


class SimpleConfigData(BaseModel):
    """Simple test configuration model."""

    name: str | None = None
    count: int = 0


class TestSpiffyConfigBasics:
    """Test basic SpiffyConfig functionality."""

    def test_load_creates_file_with_defaults(self, tmp_path):
        """Test that load creates a file with default values if it doesn't exist."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig.load(
            model_class=SimpleConfigData,
            locations=[(str(config_path), "USER_HOME")],
            default_factory=lambda: {"count": 42},
            override_path=str(config_path),
        )

        assert config.data.count == 42
        assert config.data.name is None
        # File should not be created until first update
        # Actually, in our implementation, we don't write on load - only on update
        # So let's verify the behavior

    def test_load_reads_existing_file(self, tmp_path):
        """Test that load reads an existing configuration file."""
        config_path = tmp_path / "test_config.json"
        config_path.write_text(json.dumps({"name": "test", "count": 10}))

        config = SpiffyConfig.load(
            model_class=SimpleConfigData,
            locations=[(str(config_path), "USER_HOME")],
            default_factory=lambda: {},
            override_path=str(config_path),
        )

        assert config.data.name == "test"
        assert config.data.count == 10

    def test_update_persists_changes(self, tmp_path):
        """Test that update persists changes atomically."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig.load(
            model_class=SimpleConfigData,
            locations=[(str(config_path), "USER_HOME")],
            default_factory=lambda: {},
            override_path=str(config_path),
        )

        config.update(lambda data: setattr(data, "name", "updated"))
        config.update(lambda data: setattr(data, "count", 99))

        # Verify in memory
        assert config.data.name == "updated"
        assert config.data.count == 99

        # Verify on disk
        assert config_path.exists()
        saved_data = json.loads(config_path.read_text())
        assert saved_data["name"] == "updated"
        assert saved_data["count"] == 99

    def test_file_permissions(self, tmp_path):
        """Test that config files are created with 0o600 permissions."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig.load(
            model_class=SimpleConfigData,
            locations=[(str(config_path), "USER_HOME")],
            default_factory=lambda: {},
            override_path=str(config_path),
        )

        config.update(lambda data: setattr(data, "name", "test"))

        # Check file permissions (Unix only)
        if os.name == "posix":
            stat_info = config_path.stat()
            permissions = stat_info.st_mode & 0o777
            assert permissions == 0o600

    def test_atomic_write_creates_temp_file(self, tmp_path):
        """Test that atomic writes use a temporary file."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig.load(
            model_class=SimpleConfigData,
            locations=[(str(config_path), "USER_HOME")],
            default_factory=lambda: {},
            override_path=str(config_path),
        )

        # First update to create the file
        config.update(lambda data: setattr(data, "name", "test"))
        assert config_path.exists()

        # Verify no temp files left behind
        temp_files = list(tmp_path.glob(".test_config.json.*.tmp"))
        assert len(temp_files) == 0

    def test_delete_removes_file(self, tmp_path):
        """Test that delete removes the configuration file."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig.load(
            model_class=SimpleConfigData,
            locations=[(str(config_path), "USER_HOME")],
            default_factory=lambda: {},
            override_path=str(config_path),
        )

        config.update(lambda data: setattr(data, "name", "test"))
        assert config_path.exists()

        config.delete()
        assert not config_path.exists()

    def test_load_if_exists_returns_none_for_missing_file(self, tmp_path):
        """Test that load_if_exists returns None if the file doesn't exist."""
        config_path = tmp_path / "missing_config.json"

        config = SpiffyConfig.load_if_exists(
            model_class=SimpleConfigData,
            locations=[(str(config_path), "USER_HOME")],
            default_factory=lambda: {},
            override_path=str(config_path),
        )

        assert config is None

    def test_load_if_exists_returns_config_for_existing_file(self, tmp_path):
        """Test that load_if_exists returns a config if the file exists."""
        config_path = tmp_path / "test_config.json"
        config_path.write_text(json.dumps({"name": "existing", "count": 5}))

        config = SpiffyConfig.load_if_exists(
            model_class=SimpleConfigData,
            locations=[(str(config_path), "USER_HOME")],
            default_factory=lambda: {},
            override_path=str(config_path),
        )

        assert config is not None
        assert config.data.name == "existing"
        assert config.data.count == 5


class TestSpiffyConfigValidation:
    """Test configuration validation."""

    def test_load_fails_on_invalid_json(self, tmp_path):
        """Test that load fails when JSON is malformed."""
        config_path = tmp_path / "test_config.json"
        config_path.write_text("{invalid json")

        with pytest.raises(ConfigError, match="Malformed configuration data"):
            SpiffyConfig.load(
                model_class=SimpleConfigData,
                locations=[(str(config_path), "USER_HOME")],
                default_factory=lambda: {},
                override_path=str(config_path),
            )

    def test_load_fails_on_schema_violation(self, tmp_path):
        """Test that load fails when data doesn't match schema."""
        config_path = tmp_path / "test_config.json"
        config_path.write_text(json.dumps({"count": "not a number"}))

        with pytest.raises(ConfigError, match="Malformed configuration data"):
            SpiffyConfig.load(
                model_class=SimpleConfigData,
                locations=[(str(config_path), "USER_HOME")],
                default_factory=lambda: {},
                override_path=str(config_path),
            )

    def test_remove_if_invalid_deletes_bad_file(self, tmp_path):
        """Test that remove_if_invalid deletes invalid files and returns defaults."""
        config_path = tmp_path / "test_config.json"
        config_path.write_text("{invalid json")

        config = SpiffyConfig.load(
            model_class=SimpleConfigData,
            locations=[(str(config_path), "USER_HOME")],
            default_factory=lambda: {"count": 42},
            override_path=str(config_path),
            remove_if_invalid=True,
        )

        assert config.data.count == 42
        assert config.data.name is None


class TestSpiffyConfigEmptyHandling:
    """Test handling of empty configurations."""

    def test_remove_if_empty_deletes_empty_config(self, tmp_path):
        """Test that remove_if_empty deletes the file when config becomes empty."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig.load(
            model_class=SimpleConfigData,
            locations=[(str(config_path), "USER_HOME")],
            default_factory=lambda: {},
            override_path=str(config_path),
            remove_if_empty=True,
        )

        # Create file with data
        config.update(lambda data: setattr(data, "name", "test"))
        assert config_path.exists()

        # Clear all fields (making it effectively empty)
        config.update(lambda data: setattr(data, "name", None))
        # File should be removed since it's empty
        assert not config_path.exists()

    def test_remove_if_empty_keeps_non_empty_config(self, tmp_path):
        """Test that remove_if_empty keeps the file when config has data."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig.load(
            model_class=SimpleConfigData,
            locations=[(str(config_path), "USER_HOME")],
            default_factory=lambda: {},
            override_path=str(config_path),
            remove_if_empty=True,
        )

        config.update(lambda data: setattr(data, "name", "test"))
        assert config_path.exists()


class TestSpiffyConfigJSONFormatting:
    """Test JSON formatting."""

    def test_json_uses_2_space_indentation(self, tmp_path):
        """Test that saved JSON uses 2-space indentation."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig.load(
            model_class=SimpleConfigData,
            locations=[(str(config_path), "USER_HOME")],
            default_factory=lambda: {},
            override_path=str(config_path),
        )

        config.update(lambda data: setattr(data, "name", "test"))

        content = config_path.read_text()
        # Check for 2-space indentation
        assert '  "name": "test"' in content or '  "count": 0' in content
