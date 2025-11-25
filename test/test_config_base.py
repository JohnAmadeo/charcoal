"""Tests for the base SpiffyConfig class."""

import json

import pytest
from pydantic import BaseModel

from charcoal.config.base import ConfigValidationError, SpiffyConfig


class TestModel(BaseModel):
    """Test model for configuration tests."""

    name: str = ""
    count: int = 0
    enabled: bool = False


def test_config_load_creates_default_when_not_exists(tmp_path):
    """Test that loading a non-existent config creates it with defaults."""
    config_path = tmp_path / "test_config.json"

    config = SpiffyConfig.load(
        model_class=TestModel,
        locations=[],
        initialize_fn=lambda: {"name": "default", "count": 42},
        path_override=str(config_path),
    )

    assert config.data.name == "default"
    assert config.data.count == 42
    assert config.data.enabled is False


def test_config_load_reads_existing_file(tmp_path):
    """Test that loading an existing config reads its contents."""
    config_path = tmp_path / "test_config.json"

    # Create an existing config file
    config_path.write_text(json.dumps({"name": "test", "count": 10, "enabled": True}))

    config = SpiffyConfig.load(
        model_class=TestModel,
        locations=[],
        initialize_fn=lambda: {},
        path_override=str(config_path),
    )

    assert config.data.name == "test"
    assert config.data.count == 10
    assert config.data.enabled is True


def test_config_update_persists_changes(tmp_path):
    """Test that updating config persists changes to disk."""
    config_path = tmp_path / "test_config.json"

    config = SpiffyConfig.load(
        model_class=TestModel,
        locations=[],
        initialize_fn=lambda: {"name": "initial"},
        path_override=str(config_path),
    )

    # Update the config
    config.update(lambda data: setattr(data, "name", "updated"))
    config.update(lambda data: setattr(data, "count", 99))

    # Verify changes are persisted
    saved_data = json.loads(config_path.read_text())
    assert saved_data["name"] == "updated"
    assert saved_data["count"] == 99


def test_config_atomic_write_with_permissions(tmp_path):
    """Test that config files are written with 0o600 permissions."""
    config_path = tmp_path / "test_config.json"

    config = SpiffyConfig.load(
        model_class=TestModel,
        locations=[],
        initialize_fn=lambda: {"name": "secure"},
        path_override=str(config_path),
    )

    config.update(lambda data: setattr(data, "name", "test"))

    # Check file permissions
    stat_info = config_path.stat()
    assert stat_info.st_mode & 0o777 == 0o600


def test_config_delete_removes_file(tmp_path):
    """Test that delete removes the config file."""
    config_path = tmp_path / "test_config.json"

    config = SpiffyConfig.load(
        model_class=TestModel,
        locations=[],
        initialize_fn=lambda: {},
        path_override=str(config_path),
    )

    # File should exist after update
    config.update(lambda data: setattr(data, "name", "test"))
    assert config_path.exists()

    # Delete should remove the file
    config.delete()
    assert not config_path.exists()


def test_config_remove_if_empty(tmp_path):
    """Test that config file is removed when empty if remove_if_empty is True."""
    config_path = tmp_path / "test_config.json"

    config = SpiffyConfig.load(
        model_class=TestModel,
        locations=[],
        initialize_fn=lambda: {},
        path_override=str(config_path),
        remove_if_empty=True,
    )

    # Add some data
    config.update(lambda data: setattr(data, "name", "test"))
    assert config_path.exists()

    # Clear the data (make it empty)
    config.update(lambda data: setattr(data, "name", ""))

    # File should be removed because it's now empty
    assert not config_path.exists()


def test_config_validation_error_on_malformed_data(tmp_path):
    """Test that malformed data raises ConfigValidationError."""
    config_path = tmp_path / "test_config.json"

    # Create a malformed config file (count should be int, not string)
    config_path.write_text(json.dumps({"name": "test", "count": "not_a_number"}))

    with pytest.raises(ConfigValidationError):
        SpiffyConfig.load(
            model_class=TestModel,
            locations=[],
            initialize_fn=lambda: {},
            path_override=str(config_path),
            remove_if_invalid=False,
        )


def test_config_remove_if_invalid(tmp_path):
    """Test invalid config removal and reinitialization."""
    config_path = tmp_path / "test_config.json"

    # Create a malformed config file
    config_path.write_text(json.dumps({"name": "test", "count": "not_a_number"}))

    config = SpiffyConfig.load(
        model_class=TestModel,
        locations=[],
        initialize_fn=lambda: {"name": "reinit", "count": 0},
        path_override=str(config_path),
        remove_if_invalid=True,
    )

    # Should have reinitialized with defaults
    assert config.data.name == "reinit"
    assert config.data.count == 0


def test_config_load_if_exists_returns_none_when_not_exists(tmp_path):
    """Test that load_if_exists returns None when file doesn't exist."""
    config_path = tmp_path / "test_config.json"

    config = SpiffyConfig.load_if_exists(
        model_class=TestModel,
        locations=[],
        initialize_fn=lambda: {},
        path_override=str(config_path),
    )

    assert config is None


def test_config_load_if_exists_returns_config_when_exists(tmp_path):
    """Test that load_if_exists returns config when file exists."""
    config_path = tmp_path / "test_config.json"

    # Create an existing config file
    config_path.write_text(json.dumps({"name": "exists", "count": 123}))

    config = SpiffyConfig.load_if_exists(
        model_class=TestModel,
        locations=[],
        initialize_fn=lambda: {},
        path_override=str(config_path),
    )

    assert config is not None
    assert config.data.name == "exists"
    assert config.data.count == 123


def test_config_path_property(tmp_path):
    """Test that the path property returns the config file path."""
    config_path = tmp_path / "test_config.json"

    config = SpiffyConfig.load(
        model_class=TestModel,
        locations=[],
        initialize_fn=lambda: {},
        path_override=str(config_path),
    )

    assert config.path == config_path


def test_config_creates_parent_directories(tmp_path):
    """Test that config creates parent directories if they don't exist."""
    config_path = tmp_path / "nested" / "path" / "config.json"

    config = SpiffyConfig.load(
        model_class=TestModel,
        locations=[],
        initialize_fn=lambda: {"name": "nested"},
        path_override=str(config_path),
    )

    config.update(lambda data: setattr(data, "name", "test"))

    assert config_path.exists()
    assert config_path.parent.exists()
