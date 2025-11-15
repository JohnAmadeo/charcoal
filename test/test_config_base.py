"""Tests for the base Spiffy configuration class."""

import json
from pathlib import Path

import pytest
from pydantic import BaseModel

from charcoal.config.base import ConfigValidationError, SpiffyConfig


class SampleConfigData(BaseModel):
    """Sample configuration data model for testing."""

    name: str | None = None
    count: int | None = None
    enabled: bool | None = None


class TestSpiffyConfig:
    """Tests for SpiffyConfig base class."""

    def test_load_creates_new_file_with_defaults(self, tmp_path: Path) -> None:
        """Test that load creates a new file with default values."""
        config_path = tmp_path / ".test_config"

        config = SpiffyConfig.load(
            model_class=SampleConfigData,
            initialize=lambda: {"name": "default", "count": 0},
            default_locations=[(str(config_path.name), "USER_HOME")],
            override_path=str(config_path),
            remove_if_empty=False,
            remove_if_invalid=False,
        )

        assert config.data.name == "default"
        assert config.data.count == 0
        assert config_path.exists()

        # Verify file contents
        with open(config_path) as f:
            data = json.load(f)
            assert data["name"] == "default"
            assert data["count"] == 0

    def test_load_reads_existing_file(self, tmp_path: Path) -> None:
        """Test that load reads an existing config file."""
        config_path = tmp_path / ".test_config"
        config_data = {"name": "existing", "count": 42, "enabled": True}

        with open(config_path, "w") as f:
            json.dump(config_data, f)

        config = SpiffyConfig.load(
            model_class=SampleConfigData,
            initialize=lambda: {},
            default_locations=[(str(config_path.name), "USER_HOME")],
            override_path=str(config_path),
            remove_if_empty=False,
            remove_if_invalid=False,
        )

        assert config.data.name == "existing"
        assert config.data.count == 42
        assert config.data.enabled is True

    def test_update_modifies_and_persists_data(self, tmp_path: Path) -> None:
        """Test that update modifies data and writes to disk atomically."""
        config_path = tmp_path / ".test_config"

        config = SpiffyConfig.load(
            model_class=SampleConfigData,
            initialize=lambda: {"name": "initial", "count": 0},
            default_locations=[(str(config_path.name), "USER_HOME")],
            override_path=str(config_path),
            remove_if_empty=False,
            remove_if_invalid=False,
        )

        # Update the config
        config.update(lambda data: setattr(data, "name", "updated"))
        config.update(lambda data: setattr(data, "count", 99))

        # Verify in-memory data
        assert config.data.name == "updated"
        assert config.data.count == 99

        # Verify file contents
        with open(config_path) as f:
            data = json.load(f)
            assert data["name"] == "updated"
            assert data["count"] == 99

    def test_file_has_correct_permissions(self, tmp_path: Path) -> None:
        """Test that config files are written with 0o600 permissions."""
        config_path = tmp_path / ".test_config"

        SpiffyConfig.load(
            model_class=SampleConfigData,
            initialize=lambda: {"name": "test"},
            default_locations=[(str(config_path.name), "USER_HOME")],
            override_path=str(config_path),
            remove_if_empty=False,
            remove_if_invalid=False,
        )

        # Check file permissions (owner read/write only)
        stat = config_path.stat()
        # Mask to get the permission bits
        permissions = stat.st_mode & 0o777
        assert permissions == 0o600

    def test_delete_removes_file(self, tmp_path: Path) -> None:
        """Test that delete removes the config file."""
        config_path = tmp_path / ".test_config"

        config = SpiffyConfig.load(
            model_class=SampleConfigData,
            initialize=lambda: {"name": "test"},
            default_locations=[(str(config_path.name), "USER_HOME")],
            override_path=str(config_path),
            remove_if_empty=False,
            remove_if_invalid=False,
        )

        assert config_path.exists()

        config.delete()

        assert not config_path.exists()

    def test_remove_if_empty_deletes_empty_config(self, tmp_path: Path) -> None:
        """Test that remove_if_empty deletes the file when config is empty."""
        config_path = tmp_path / ".test_config"

        config = SpiffyConfig.load(
            model_class=SampleConfigData,
            initialize=lambda: {"name": "test"},
            default_locations=[(str(config_path.name), "USER_HOME")],
            override_path=str(config_path),
            remove_if_empty=True,  # Enable auto-removal
            remove_if_invalid=False,
        )

        assert config_path.exists()

        # Clear all fields to make it empty
        config.update(lambda data: setattr(data, "name", None))

        # File should be deleted
        assert not config_path.exists()

    def test_load_if_exists_returns_none_when_missing(self, tmp_path: Path) -> None:
        """Test that load_if_exists returns None when file doesn't exist."""
        config_path = tmp_path / ".test_config"

        config = SpiffyConfig.load_if_exists(
            model_class=SampleConfigData,
            initialize=lambda: {},
            default_locations=[(str(config_path.name), "USER_HOME")],
            override_path=str(config_path),
            remove_if_empty=False,
            remove_if_invalid=False,
        )

        assert config is None
        assert not config_path.exists()

    def test_load_if_exists_returns_config_when_present(self, tmp_path: Path) -> None:
        """Test that load_if_exists returns config when file exists."""
        config_path = tmp_path / ".test_config"
        config_data = {"name": "existing"}

        with open(config_path, "w") as f:
            json.dump(config_data, f)

        config = SpiffyConfig.load_if_exists(
            model_class=SampleConfigData,
            initialize=lambda: {},
            default_locations=[(str(config_path.name), "USER_HOME")],
            override_path=str(config_path),
            remove_if_empty=False,
            remove_if_invalid=False,
        )

        assert config is not None
        assert config.data.name == "existing"

    def test_validation_error_raised_for_malformed_data(self, tmp_path: Path) -> None:
        """Test that malformed data raises ConfigValidationError."""
        config_path = tmp_path / ".test_config"

        # Write invalid JSON
        with open(config_path, "w") as f:
            f.write("{ invalid json")

        with pytest.raises(ConfigValidationError, match="Malformed data"):
            SpiffyConfig.load(
                model_class=SampleConfigData,
                initialize=lambda: {},
                default_locations=[(str(config_path.name), "USER_HOME")],
                override_path=str(config_path),
                remove_if_empty=False,
                remove_if_invalid=False,
            )

    def test_remove_if_invalid_reinitializes_malformed_data(self, tmp_path: Path) -> None:
        """Test that remove_if_invalid deletes and reinitializes malformed data."""
        config_path = tmp_path / ".test_config"

        # Write invalid JSON
        with open(config_path, "w") as f:
            f.write("{ invalid json")

        config = SpiffyConfig.load(
            model_class=SampleConfigData,
            initialize=lambda: {"name": "default"},
            default_locations=[(str(config_path.name), "USER_HOME")],
            override_path=str(config_path),
            remove_if_empty=False,
            remove_if_invalid=True,  # Enable auto-recovery
        )

        # Should have default values
        assert config.data.name == "default"

        # File should exist with valid data
        assert config_path.exists()
        with open(config_path) as f:
            data = json.load(f)
            assert data["name"] == "default"

    def test_json_formatting_uses_2_space_indent(self, tmp_path: Path) -> None:
        """Test that JSON is formatted with 2-space indentation."""
        config_path = tmp_path / ".test_config"

        SpiffyConfig.load(
            model_class=SampleConfigData,
            initialize=lambda: {"name": "test", "count": 42},
            default_locations=[(str(config_path.name), "USER_HOME")],
            override_path=str(config_path),
            remove_if_empty=False,
            remove_if_invalid=False,
        )

        # Read raw file contents
        with open(config_path) as f:
            contents = f.read()

        # Verify formatting (2-space indent and trailing newline)
        expected = '{\n  "name": "test",\n  "count": 42\n}\n'
        assert contents == expected

    def test_atomic_write_prevents_corruption(self, tmp_path: Path) -> None:
        """Test that atomic writes use temp file + rename pattern."""
        config_path = tmp_path / ".test_config"

        config = SpiffyConfig.load(
            model_class=SampleConfigData,
            initialize=lambda: {"name": "test"},
            default_locations=[(str(config_path.name), "USER_HOME")],
            override_path=str(config_path),
            remove_if_empty=False,
            remove_if_invalid=False,
        )

        # Update and verify no temp files left behind
        config.update(lambda data: setattr(data, "name", "updated"))

        # Check that no .tmp files remain
        temp_files = list(tmp_path.glob(".*.tmp*"))
        assert len(temp_files) == 0

        # Verify the actual file exists and has correct data
        assert config_path.exists()
        with open(config_path) as f:
            data = json.load(f)
            assert data["name"] == "updated"
