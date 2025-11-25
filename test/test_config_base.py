"""Tests for base configuration class."""

import json
import os
import tempfile
from pathlib import Path
from typing import Any, Callable, Optional

import pytest
from pydantic import BaseModel

from charcoal.config.base import ConfigFactory, SpiffyConfig


class SimpleModel(BaseModel):
    """Simple test model."""

    name: Optional[str] = None
    value: int = 0


class SimpleHelpers:
    """Simple test helpers."""

    def __init__(self, data: SimpleModel):
        self.data = data


@pytest.fixture
def temp_config_file():
    """Create a temporary config file."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        temp_path = f.name
    yield temp_path
    if os.path.exists(temp_path):
        os.remove(temp_path)


def test_config_factory_initialization(temp_config_file):
    """Test ConfigFactory initialization."""
    factory = ConfigFactory(
        model_class=SimpleModel,
        default_locations=[("test.json", "HOME")],
        initialize=lambda: {"name": "test", "value": 42},
        helper_functions=lambda data: SimpleHelpers(data),
    )
    assert factory.model_class == SimpleModel
    assert factory.remove_if_empty is False


def test_load_creates_default_config(temp_config_file):
    """Test that load creates a config with default values if file doesn't exist."""
    factory = ConfigFactory(
        model_class=SimpleModel,
        default_locations=[(temp_config_file, "HOME")],
        initialize=lambda: {"name": "default", "value": 10},
        helper_functions=lambda data: SimpleHelpers(data),
    )

    # Remove the file if it exists
    if os.path.exists(temp_config_file):
        os.remove(temp_config_file)

    config = factory.load(override_path=temp_config_file)
    assert config.data.name == "default"
    assert config.data.value == 10


def test_load_reads_existing_config(temp_config_file):
    """Test that load reads an existing config file."""
    # Write initial config
    initial_data = {"name": "initial", "value": 99}
    with open(temp_config_file, "w") as f:
        json.dump(initial_data, f)

    factory = ConfigFactory(
        model_class=SimpleModel,
        default_locations=[(temp_config_file, "HOME")],
        initialize=lambda: {"name": "default"},
        helper_functions=lambda data: SimpleHelpers(data),
    )

    config = factory.load(override_path=temp_config_file)
    assert config.data.name == "initial"
    assert config.data.value == 99


def test_update_persists_to_disk(temp_config_file):
    """Test that update writes changes to disk."""
    factory = ConfigFactory(
        model_class=SimpleModel,
        default_locations=[(temp_config_file, "HOME")],
        initialize=lambda: {"name": "test", "value": 1},
        helper_functions=lambda data: SimpleHelpers(data),
    )

    if os.path.exists(temp_config_file):
        os.remove(temp_config_file)

    config = factory.load(override_path=temp_config_file)
    config.update(lambda data: setattr(data, "value", 42))

    # Verify file was written
    assert os.path.exists(temp_config_file)

    # Read back and verify
    with open(temp_config_file, "r") as f:
        persisted = json.load(f)
    assert persisted["value"] == 42


def test_delete_removes_config_file(temp_config_file):
    """Test that delete removes the config file."""
    # Create initial file
    with open(temp_config_file, "w") as f:
        json.dump({"name": "test"}, f)

    factory = ConfigFactory(
        model_class=SimpleModel,
        default_locations=[(temp_config_file, "HOME")],
        initialize=lambda: {},
        helper_functions=lambda data: SimpleHelpers(data),
    )

    config = factory.load(override_path=temp_config_file)
    assert os.path.exists(temp_config_file)

    config.delete()
    assert not os.path.exists(temp_config_file)


def test_load_if_exists_returns_none_when_missing(temp_config_file):
    """Test that load_if_exists returns None if file doesn't exist."""
    if os.path.exists(temp_config_file):
        os.remove(temp_config_file)

    factory = ConfigFactory(
        model_class=SimpleModel,
        default_locations=[(temp_config_file, "HOME")],
        initialize=lambda: {},
        helper_functions=lambda data: SimpleHelpers(data),
    )

    config = factory.load_if_exists(override_path=temp_config_file)
    assert config is None


def test_load_if_exists_returns_config_when_present(temp_config_file):
    """Test that load_if_exists returns config if file exists."""
    with open(temp_config_file, "w") as f:
        json.dump({"name": "exists"}, f)

    factory = ConfigFactory(
        model_class=SimpleModel,
        default_locations=[(temp_config_file, "HOME")],
        initialize=lambda: {},
        helper_functions=lambda data: SimpleHelpers(data),
    )

    config = factory.load_if_exists(override_path=temp_config_file)
    assert config is not None
    assert config.data.name == "exists"


def test_atomic_write_creates_parent_directory(temp_config_file):
    """Test that atomic write creates parent directory."""
    nested_path = os.path.join(temp_config_file, "subdir", "config.json")

    factory = ConfigFactory(
        model_class=SimpleModel,
        default_locations=[(nested_path, "HOME")],
        initialize=lambda: {"name": "nested"},
        helper_functions=lambda data: SimpleHelpers(data),
    )

    config = factory.load(override_path=nested_path)
    config.update(lambda data: setattr(data, "name", "updated"))

    assert os.path.exists(nested_path)

    # Clean up
    import shutil
    parent = os.path.dirname(nested_path)
    if os.path.exists(parent):
        shutil.rmtree(parent)


def test_config_file_permissions(temp_config_file):
    """Test that config files are created with 0o600 permissions."""
    factory = ConfigFactory(
        model_class=SimpleModel,
        default_locations=[(temp_config_file, "HOME")],
        initialize=lambda: {"name": "test"},
        helper_functions=lambda data: SimpleHelpers(data),
    )

    if os.path.exists(temp_config_file):
        os.remove(temp_config_file)

    config = factory.load(override_path=temp_config_file)
    config.update(lambda data: setattr(data, "value", 1))

    # Check permissions
    mode = os.stat(temp_config_file).st_mode & 0o777
    assert mode == 0o600


def test_remove_if_empty_deletes_empty_config(temp_config_file):
    """Test that remove_if_empty deletes empty configs."""
    factory = ConfigFactory(
        model_class=SimpleModel,
        default_locations=[(temp_config_file, "HOME")],
        initialize=lambda: {},
        helper_functions=lambda data: SimpleHelpers(data),
        remove_if_empty=True,
    )

    if os.path.exists(temp_config_file):
        os.remove(temp_config_file)

    config = factory.load(override_path=temp_config_file)
    # Set all fields to empty/default
    config.update(lambda data: None)

    # File should be deleted since config is empty
    assert not os.path.exists(temp_config_file)


def test_remove_if_invalid_recovers_from_corruption(temp_config_file):
    """Test that remove_if_invalid recovers from corrupted config."""
    # Write corrupted JSON
    with open(temp_config_file, "w") as f:
        f.write("{invalid json")

    factory = ConfigFactory(
        model_class=SimpleModel,
        default_locations=[(temp_config_file, "HOME")],
        initialize=lambda: {"name": "recovered", "value": 0},
        helper_functions=lambda data: SimpleHelpers(data),
        remove_if_invalid=True,
    )

    config = factory.load(override_path=temp_config_file)
    assert config.data.name == "recovered"
    assert config.data.value == 0


def test_helper_functions_accessible(temp_config_file):
    """Test that helper functions are accessible through config."""
    factory = ConfigFactory(
        model_class=SimpleModel,
        default_locations=[(temp_config_file, "HOME")],
        initialize=lambda: {"name": "test"},
        helper_functions=lambda data: SimpleHelpers(data),
    )

    config = factory.load(override_path=temp_config_file)
    # SimpleHelpers should be accessible
    assert hasattr(config._helper_fns, "data")
    assert config._helper_fns.data.name == "test"
