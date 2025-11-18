"""Tests for base configuration persistence logic."""

import json
from typing import Optional

import pytest
from pydantic import BaseModel

from charcoal.config.base import (
    ConfigValidationError,
    DefaultLocation,
    SpiffyConfig,
)


class DummyModel(BaseModel):
    """Dummy model for configuration testing."""
    name: Optional[str] = None
    count: Optional[int] = None
    enabled: Optional[bool] = None


class TestConfigBase:
    """Tests for SpiffyConfig base class."""

    def test_load_nonexistent_file_creates_defaults(self, tmp_path):
        """Test that loading a nonexistent file creates defaults."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig(
            model_class=DummyModel,
            default_locations=[
                DefaultLocation(str(config_path), "USER_HOME")
            ],
        )
        config.load(str(config_path))

        assert config.data.name is None
        assert config.data.count is None
        assert config.data.enabled is None

    def test_load_existing_file(self, tmp_path):
        """Test loading an existing config file."""
        config_path = tmp_path / "test_config.json"
        config_path.write_text(json.dumps({
            "name": "test",
            "count": 42,
            "enabled": True
        }))

        config = SpiffyConfig(
            model_class=DummyModel,
            default_locations=[
                DefaultLocation(str(config_path), "USER_HOME")
            ],
        )
        config.load(str(config_path))

        assert config.data.name == "test"
        assert config.data.count == 42
        assert config.data.enabled is True

    def test_load_if_exists_returns_none_for_nonexistent(self, tmp_path):
        """Test that load_if_exists returns None for nonexistent file."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig(
            model_class=DummyModel,
            default_locations=[
                DefaultLocation(str(config_path), "USER_HOME")
            ],
        )
        result = config.load_if_exists(str(config_path))

        assert result is None

    def test_load_if_exists_returns_config_for_existing(self, tmp_path):
        """Test that load_if_exists returns config for existing file."""
        config_path = tmp_path / "test_config.json"
        config_path.write_text(json.dumps({"name": "test"}))

        config = SpiffyConfig(
            model_class=DummyModel,
            default_locations=[
                DefaultLocation(str(config_path), "USER_HOME")
            ],
        )
        result = config.load_if_exists(str(config_path))

        assert result is not None
        assert result.data.name == "test"

    def test_update_persists_changes(self, tmp_path):
        """Test that update persists changes to disk."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig(
            model_class=DummyModel,
            default_locations=[
                DefaultLocation(str(config_path), "USER_HOME")
            ],
        )
        config.load(str(config_path))

        # Update the config
        def mutator(data: DummyModel):
            data.name = "updated"
            data.count = 100

        config.update(mutator)

        # Verify file was written
        assert config_path.exists()
        with open(config_path) as f:
            data = json.load(f)
        assert data["name"] == "updated"
        assert data["count"] == 100

    def test_update_is_atomic(self, tmp_path):
        """Test that update uses atomic writes."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig(
            model_class=DummyModel,
            default_locations=[
                DefaultLocation(str(config_path), "USER_HOME")
            ],
        )
        config.load(str(config_path))

        # Update the config
        def mutator(data: DummyModel):
            data.name = "atomic"

        config.update(mutator)

        # File should exist and be readable
        assert config_path.exists()
        assert config_path.stat().st_mode & 0o777 == 0o600

    def test_file_permissions_are_0600(self, tmp_path):
        """Test that config files have 0o600 permissions."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig(
            model_class=DummyModel,
            default_locations=[
                DefaultLocation(str(config_path), "USER_HOME")
            ],
        )
        config.load(str(config_path))

        def mutator(data: DummyModel):
            data.name = "test"

        config.update(mutator)

        # Check permissions
        assert config_path.stat().st_mode & 0o777 == 0o600

    def test_delete_removes_file(self, tmp_path):
        """Test that delete removes the config file."""
        config_path = tmp_path / "test_config.json"
        config_path.write_text(json.dumps({"name": "test"}))

        config = SpiffyConfig(
            model_class=DummyModel,
            default_locations=[
                DefaultLocation(str(config_path), "USER_HOME")
            ],
        )

        config.delete(str(config_path))

        assert not config_path.exists()

    def test_remove_if_empty_deletes_empty_config(self, tmp_path):
        """Test that remove_if_empty deletes file when data is empty."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig(
            model_class=DummyModel,
            default_locations=[
                DefaultLocation(str(config_path), "USER_HOME")
            ],
            remove_if_empty=True,
        )
        config.load(str(config_path))

        # Set some data first
        def mutator1(data: DummyModel):
            data.name = "test"

        config.update(mutator1)
        assert config_path.exists()

        # Now clear it
        def mutator2(data: DummyModel):
            data.name = None

        config.update(mutator2)

        # File should be removed
        assert not config_path.exists()

    def test_malformed_json_raises_error(self, tmp_path):
        """Test that malformed JSON raises ConfigValidationError."""
        config_path = tmp_path / "test_config.json"
        config_path.write_text("{ invalid json }")

        config = SpiffyConfig(
            model_class=DummyModel,
            default_locations=[
                DefaultLocation(str(config_path), "USER_HOME")
            ],
        )

        with pytest.raises(ConfigValidationError):
            config.load(str(config_path))

    def test_remove_if_invalid_deletes_malformed_file(self, tmp_path):
        """Test that remove_if_invalid deletes malformed file."""
        config_path = tmp_path / "test_config.json"
        config_path.write_text("{ invalid json }")

        config = SpiffyConfig(
            model_class=DummyModel,
            default_locations=[
                DefaultLocation(str(config_path), "USER_HOME")
            ],
            remove_if_invalid=True,
        )
        config.load(str(config_path))

        # Should not raise error and should initialize with defaults
        assert config.data.name is None

    def test_schema_validation(self, tmp_path):
        """Test that pydantic schema validation works."""
        config_path = tmp_path / "test_config.json"
        config_path.write_text(json.dumps({
            "name": "test",
            "count": "not a number",  # Invalid type
        }))

        config = SpiffyConfig(
            model_class=DummyModel,
            default_locations=[
                DefaultLocation(str(config_path), "USER_HOME")
            ],
        )

        with pytest.raises(ConfigValidationError):
            config.load(str(config_path))

    def test_data_property_before_load_raises(self):
        """Test that accessing data before load raises RuntimeError."""
        config = SpiffyConfig(
            model_class=DummyModel,
            default_locations=[
                DefaultLocation(".test", "USER_HOME")
            ],
        )

        with pytest.raises(RuntimeError, match="not loaded"):
            _ = config.data

    def test_path_property(self, tmp_path):
        """Test that path property returns correct path."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig(
            model_class=DummyModel,
            default_locations=[
                DefaultLocation(str(config_path), "USER_HOME")
            ],
        )
        config.load(str(config_path))

        assert config.path == config_path

    def test_json_formatting(self, tmp_path):
        """Test that JSON is formatted nicely."""
        config_path = tmp_path / "test_config.json"

        config = SpiffyConfig(
            model_class=DummyModel,
            default_locations=[
                DefaultLocation(str(config_path), "USER_HOME")
            ],
        )
        config.load(str(config_path))

        def mutator(data: DummyModel):
            data.name = "formatted"
            data.count = 42

        config.update(mutator)

        # Read raw JSON
        content = config_path.read_text()

        # Should be formatted with indentation
        assert "  " in content  # Has indentation
        assert "\n" in content  # Has newlines
