"""Tests for base configuration functionality."""

import json
import tempfile
from pathlib import Path

import pytest
from pydantic import BaseModel

from charcoal.config.base import ConfigError, SpiffyConfig


class TestConfigData(BaseModel):
    """Test pydantic model."""

    name: str = "default"
    count: int = 0
    enabled: bool = True


class TestConfig(SpiffyConfig[TestConfigData]):
    """Test configuration class."""

    model_class = TestConfigData
    remove_if_empty = False
    remove_if_invalid = False

    @classmethod
    def get_default_data(cls) -> TestConfigData:
        return TestConfigData(name="test", count=42)


@pytest.fixture
def temp_config_dir(tmp_path):
    """Create a temporary directory for config files."""
    return tmp_path


@pytest.fixture
def test_config_path(temp_config_dir):
    """Create a path for test config."""
    return temp_config_dir / "test_config.json"


class TestSpiffyConfigBasics:
    """Test basic configuration operations."""

    def test_load_creates_default_config(self, test_config_path):
        """Test that load() creates a new config with defaults if file doesn't exist."""
        TestConfig.file_path = test_config_path
        config = TestConfig.load()

        assert config.data.name == "test"
        assert config.data.count == 42
        assert test_config_path.exists()

    def test_load_reads_existing_config(self, test_config_path):
        """Test that load() reads existing config from disk."""
        # Create a config file manually
        test_config_path.write_text(json.dumps({"name": "custom", "count": 100, "enabled": False}))

        TestConfig.file_path = test_config_path
        config = TestConfig.load()

        assert config.data.name == "custom"
        assert config.data.count == 100
        assert config.data.enabled is False

    def test_load_if_exists_returns_none_when_missing(self, test_config_path):
        """Test that load_if_exists() returns None when file doesn't exist."""
        TestConfig.file_path = test_config_path
        config = TestConfig.load_if_exists()

        assert config is None
        assert not test_config_path.exists()

    def test_load_if_exists_returns_config_when_present(self, test_config_path):
        """Test that load_if_exists() returns config when file exists."""
        test_config_path.write_text(json.dumps({"name": "existing", "count": 99, "enabled": True}))

        TestConfig.file_path = test_config_path
        config = TestConfig.load_if_exists()

        assert config is not None
        assert config.data.name == "existing"
        assert config.data.count == 99


class TestSpiffyConfigPersistence:
    """Test configuration persistence operations."""

    def test_update_persists_changes(self, test_config_path):
        """Test that update() persists changes to disk."""
        TestConfig.file_path = test_config_path
        config = TestConfig.load()

        config.update(name="updated", count=200)

        # Reload and verify
        config2 = TestConfig.load()
        assert config2.data.name == "updated"
        assert config2.data.count == 200

    def test_save_writes_to_disk(self, test_config_path):
        """Test that save() writes config to disk."""
        TestConfig.file_path = test_config_path
        config = TestConfig.load()
        config.data.name = "modified"
        config.save()

        # Read the file directly
        data = json.loads(test_config_path.read_text())
        assert data["name"] == "modified"

    def test_delete_removes_file(self, test_config_path):
        """Test that delete() removes the config file."""
        TestConfig.file_path = test_config_path
        config = TestConfig.load()
        assert test_config_path.exists()

        config.delete()
        assert not test_config_path.exists()

    def test_delete_is_idempotent(self, test_config_path):
        """Test that delete() can be called multiple times safely."""
        TestConfig.file_path = test_config_path
        config = TestConfig.load()

        config.delete()
        config.delete()  # Should not raise
        assert not test_config_path.exists()


class TestSpiffyConfigAtomicWrites:
    """Test atomic write functionality."""

    def test_atomic_write_uses_temp_file(self, test_config_path, monkeypatch):
        """Test that save() uses a temporary file for atomic writes."""
        temp_files_created = []

        original_mkstemp = tempfile.mkstemp

        def tracked_mkstemp(*args, **kwargs):
            fd, path = original_mkstemp(*args, **kwargs)
            temp_files_created.append(path)
            return fd, path

        monkeypatch.setattr(tempfile, "mkstemp", tracked_mkstemp)

        TestConfig.file_path = test_config_path
        config = TestConfig.load()
        config.save()

        # Verify a temp file was created
        assert len(temp_files_created) >= 1
        # Verify temp file was cleaned up
        for temp_file in temp_files_created:
            assert not Path(temp_file).exists()

    def test_file_permissions_are_restrictive(self, test_config_path):
        """Test that config files are created with 0o600 permissions."""
        TestConfig.file_path = test_config_path
        TestConfig.load()

        # Check file permissions (owner read/write only)
        stat = test_config_path.stat()
        permissions = stat.st_mode & 0o777
        assert permissions == 0o600


class TestSpiffyConfigValidation:
    """Test configuration validation."""

    def test_invalid_json_raises_error(self, test_config_path):
        """Test that invalid JSON raises ConfigError."""
        test_config_path.write_text("not valid json{")

        TestConfig.file_path = test_config_path
        with pytest.raises(ConfigError, match="Invalid JSON"):
            TestConfig.load()

    def test_invalid_schema_raises_error(self, test_config_path):
        """Test that schema validation failures raise ConfigError."""
        # Write data that doesn't match schema (count should be int)
        test_config_path.write_text(json.dumps({"name": "test", "count": "not an int"}))

        TestConfig.file_path = test_config_path
        with pytest.raises(ConfigError, match="Invalid configuration"):
            TestConfig.load()

    def test_remove_if_invalid_deletes_bad_config(self, test_config_path):
        """Test that remove_if_invalid=True removes invalid configs."""

        class LenientTestConfig(TestConfig):
            remove_if_invalid = True

        test_config_path.write_text("invalid json")

        LenientTestConfig.file_path = test_config_path
        config = LenientTestConfig.load()

        # Should have removed bad file and created default
        assert config.data.name == "test"
        assert config.data.count == 42


class TestSpiffyConfigEmptyHandling:
    """Test empty configuration handling."""

    def test_remove_if_empty_deletes_empty_config(self, test_config_path):
        """Test that remove_if_empty=True removes empty configs."""

        class EmptyRemovingConfig(TestConfig):
            remove_if_empty = True

        EmptyRemovingConfig.file_path = test_config_path
        config = EmptyRemovingConfig.load()

        # Create empty config
        config.data.name = ""
        config.data.count = 0
        config.data.enabled = False
        config.save()

        # File should not exist (removed because empty)
        assert not test_config_path.exists()

    def test_non_empty_config_is_not_removed(self, test_config_path):
        """Test that non-empty configs are kept even with remove_if_empty=True."""

        class EmptyRemovingConfig(TestConfig):
            remove_if_empty = True

        EmptyRemovingConfig.file_path = test_config_path
        config = EmptyRemovingConfig.load()

        config.data.name = "not empty"
        config.save()

        # File should exist (not empty)
        assert test_config_path.exists()


class TestSpiffyConfigJsonFormatting:
    """Test JSON formatting."""

    def test_json_uses_2_space_indentation(self, test_config_path):
        """Test that JSON is formatted with 2-space indentation."""
        TestConfig.file_path = test_config_path
        config = TestConfig.load()
        config.save()

        content = test_config_path.read_text()
        # Check that there's 2-space indentation
        assert '\n  "name"' in content or "\n  \"name\"" in content

    def test_json_includes_all_fields(self, test_config_path):
        """Test that JSON includes all fields even if None."""
        TestConfig.file_path = test_config_path
        config = TestConfig.load()
        config.save()

        data = json.loads(test_config_path.read_text())
        assert "name" in data
        assert "count" in data
        assert "enabled" in data
