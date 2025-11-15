"""Tests for upgrade message configuration."""

import pytest

from charcoal.config.upgrade_message_config import UpgradeMessageConfig


@pytest.fixture
def temp_config_dir(tmp_path, monkeypatch):
    """Create a temporary directory for config files."""
    monkeypatch.setenv("HOME", str(tmp_path))
    return tmp_path


@pytest.fixture
def upgrade_message_config_path(temp_config_dir):
    """Create a path for upgrade message config."""
    return temp_config_dir / ".graphite_upgrade_message"


class TestUpgradeMessageConfigBasics:
    """Test basic upgrade message configuration operations."""

    def test_load_creates_empty_config(self, upgrade_message_config_path, monkeypatch):
        """Test that load() creates an empty upgrade message config."""
        monkeypatch.setattr(
            "charcoal.config.upgrade_message_config.get_upgrade_message_config_path",
            lambda: upgrade_message_config_path,
        )
        UpgradeMessageConfig.file_path = upgrade_message_config_path

        UpgradeMessageConfig.load()

        # Empty configs are removed, so file shouldn't exist
        assert not upgrade_message_config_path.exists()

    def test_has_shown_message_false_by_default(self, upgrade_message_config_path, monkeypatch):
        """Test that has_shown_message() returns False by default."""
        monkeypatch.setattr(
            "charcoal.config.upgrade_message_config.get_upgrade_message_config_path",
            lambda: upgrade_message_config_path,
        )
        UpgradeMessageConfig.file_path = upgrade_message_config_path

        config = UpgradeMessageConfig.load()

        assert config.has_shown_message("test message", "1.0.0") is False

    def test_is_snoozed_false_by_default(self, upgrade_message_config_path, monkeypatch):
        """Test that is_snoozed() returns False by default."""
        monkeypatch.setattr(
            "charcoal.config.upgrade_message_config.get_upgrade_message_config_path",
            lambda: upgrade_message_config_path,
        )
        UpgradeMessageConfig.file_path = upgrade_message_config_path

        config = UpgradeMessageConfig.load()

        assert config.is_snoozed("2024-01-01") is False


class TestUpgradeMessageConfigTracking:
    """Test upgrade message tracking."""

    def test_mark_shown(self, upgrade_message_config_path, monkeypatch):
        """Test marking a message as shown."""
        monkeypatch.setattr(
            "charcoal.config.upgrade_message_config.get_upgrade_message_config_path",
            lambda: upgrade_message_config_path,
        )
        UpgradeMessageConfig.file_path = upgrade_message_config_path

        config = UpgradeMessageConfig.load()
        config.mark_shown("Upgrade available", "1.2.0", "2024-01-01")

        assert config.has_shown_message("Upgrade available", "1.2.0") is True
        assert config.data.last_shown_date == "2024-01-01"
        assert upgrade_message_config_path.exists()

    def test_has_shown_message_checks_exact_match(self, upgrade_message_config_path, monkeypatch):
        """Test that has_shown_message() checks for exact match."""
        monkeypatch.setattr(
            "charcoal.config.upgrade_message_config.get_upgrade_message_config_path",
            lambda: upgrade_message_config_path,
        )
        UpgradeMessageConfig.file_path = upgrade_message_config_path

        config = UpgradeMessageConfig.load()
        config.mark_shown("Upgrade available", "1.2.0", "2024-01-01")

        # Exact match should return True
        assert config.has_shown_message("Upgrade available", "1.2.0") is True

        # Different message should return False
        assert config.has_shown_message("Different message", "1.2.0") is False

        # Different version should return False
        assert config.has_shown_message("Upgrade available", "1.3.0") is False


class TestUpgradeMessageConfigSnooze:
    """Test upgrade message snooze functionality."""

    def test_snooze_until(self, upgrade_message_config_path, monkeypatch):
        """Test snoozing messages until a specific date."""
        monkeypatch.setattr(
            "charcoal.config.upgrade_message_config.get_upgrade_message_config_path",
            lambda: upgrade_message_config_path,
        )
        UpgradeMessageConfig.file_path = upgrade_message_config_path

        config = UpgradeMessageConfig.load()
        config.snooze_until("2024-02-01")

        assert config.is_snoozed("2024-01-15") is True
        assert upgrade_message_config_path.exists()

    def test_snooze_expires(self, upgrade_message_config_path, monkeypatch):
        """Test that snooze expires after the specified date."""
        monkeypatch.setattr(
            "charcoal.config.upgrade_message_config.get_upgrade_message_config_path",
            lambda: upgrade_message_config_path,
        )
        UpgradeMessageConfig.file_path = upgrade_message_config_path

        config = UpgradeMessageConfig.load()
        config.snooze_until("2024-02-01")

        # Before snooze date
        assert config.is_snoozed("2024-01-15") is True

        # On snooze date (not snoozed because current >= snooze)
        assert config.is_snoozed("2024-02-01") is False

        # After snooze date
        assert config.is_snoozed("2024-02-15") is False

    def test_clear_snooze(self, upgrade_message_config_path, monkeypatch):
        """Test clearing the snooze setting."""
        monkeypatch.setattr(
            "charcoal.config.upgrade_message_config.get_upgrade_message_config_path",
            lambda: upgrade_message_config_path,
        )
        UpgradeMessageConfig.file_path = upgrade_message_config_path

        config = UpgradeMessageConfig.load()
        config.snooze_until("2024-02-01")

        assert config.is_snoozed("2024-01-15") is True

        config.clear_snooze()

        assert config.is_snoozed("2024-01-15") is False


class TestUpgradeMessageConfigPersistence:
    """Test upgrade message configuration persistence."""

    def test_shown_message_persists_across_loads(self, upgrade_message_config_path, monkeypatch):
        """Test that shown messages persist across loads."""
        monkeypatch.setattr(
            "charcoal.config.upgrade_message_config.get_upgrade_message_config_path",
            lambda: upgrade_message_config_path,
        )
        UpgradeMessageConfig.file_path = upgrade_message_config_path

        config1 = UpgradeMessageConfig.load()
        config1.mark_shown("Upgrade available", "1.2.0", "2024-01-01")

        # Reload config
        config2 = UpgradeMessageConfig.load()

        assert config2.has_shown_message("Upgrade available", "1.2.0") is True

    def test_snooze_persists_across_loads(self, upgrade_message_config_path, monkeypatch):
        """Test that snooze state persists across loads."""
        monkeypatch.setattr(
            "charcoal.config.upgrade_message_config.get_upgrade_message_config_path",
            lambda: upgrade_message_config_path,
        )
        UpgradeMessageConfig.file_path = upgrade_message_config_path

        config1 = UpgradeMessageConfig.load()
        config1.snooze_until("2024-02-01")

        # Reload config
        config2 = UpgradeMessageConfig.load()

        assert config2.is_snoozed("2024-01-15") is True
