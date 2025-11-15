"""Tests for continuation configuration."""


import pytest

from charcoal.config.continuation_config import ContinuationConfig


@pytest.fixture
def temp_git_repo(tmp_path, monkeypatch):
    """Create a temporary git repository."""
    repo_dir = tmp_path / "test_repo"
    repo_dir.mkdir()

    # Change to the repo directory
    monkeypatch.chdir(repo_dir)

    return repo_dir


@pytest.fixture
def continuation_config_path(temp_git_repo):
    """Create a path for continuation config."""
    return temp_git_repo / ".gtcontinue"


class TestContinuationConfigBasics:
    """Test basic continuation configuration operations."""

    def test_load_if_exists_returns_none_when_missing(self, continuation_config_path, monkeypatch):
        """Test that load_if_exists() returns None when file doesn't exist."""
        monkeypatch.setattr(
            "charcoal.config.continuation_config.get_continuation_config_path",
            lambda: continuation_config_path,
        )

        config = ContinuationConfig.load_if_exists()

        assert config is None
        assert not continuation_config_path.exists()

    def test_set_continuation_creates_file(self, continuation_config_path, monkeypatch):
        """Test that setting continuation creates the file."""
        monkeypatch.setattr(
            "charcoal.config.continuation_config.get_continuation_config_path",
            lambda: continuation_config_path,
        )

        config = ContinuationConfig.load()
        config.set_continuation("rebase", ["--continue"], {"branch": "feature"})

        assert continuation_config_path.exists()

    def test_has_continuation_false_by_default(self, continuation_config_path, monkeypatch):
        """Test that has_continuation() returns False by default."""
        monkeypatch.setattr(
            "charcoal.config.continuation_config.get_continuation_config_path",
            lambda: continuation_config_path,
        )

        config = ContinuationConfig.load()

        assert config.has_continuation() is False

    def test_has_continuation_true_after_set(self, continuation_config_path, monkeypatch):
        """Test that has_continuation() returns True after setting."""
        monkeypatch.setattr(
            "charcoal.config.continuation_config.get_continuation_config_path",
            lambda: continuation_config_path,
        )

        config = ContinuationConfig.load()
        config.set_continuation("rebase", ["--continue"])

        assert config.has_continuation() is True


class TestContinuationConfigOperations:
    """Test continuation configuration operations."""

    def test_get_command(self, continuation_config_path, monkeypatch):
        """Test getting the continuation command."""
        monkeypatch.setattr(
            "charcoal.config.continuation_config.get_continuation_config_path",
            lambda: continuation_config_path,
        )

        config = ContinuationConfig.load()
        config.set_continuation("rebase", ["--continue"])

        assert config.get_command() == "rebase"

    def test_get_args(self, continuation_config_path, monkeypatch):
        """Test getting the continuation arguments."""
        monkeypatch.setattr(
            "charcoal.config.continuation_config.get_continuation_config_path",
            lambda: continuation_config_path,
        )

        config = ContinuationConfig.load()
        config.set_continuation("rebase", ["--continue", "--skip"])

        assert config.get_args() == ["--continue", "--skip"]

    def test_get_state(self, continuation_config_path, monkeypatch):
        """Test getting state values."""
        monkeypatch.setattr(
            "charcoal.config.continuation_config.get_continuation_config_path",
            lambda: continuation_config_path,
        )

        config = ContinuationConfig.load()
        config.set_continuation("rebase", [], {"branch": "feature", "commit": "abc123"})

        assert config.get_state("branch") == "feature"
        assert config.get_state("commit") == "abc123"

    def test_get_state_with_default(self, continuation_config_path, monkeypatch):
        """Test getting state with default value."""
        monkeypatch.setattr(
            "charcoal.config.continuation_config.get_continuation_config_path",
            lambda: continuation_config_path,
        )

        config = ContinuationConfig.load()

        assert config.get_state("missing", "default") == "default"

    def test_clear_removes_file(self, continuation_config_path, monkeypatch):
        """Test that clear() removes the continuation file."""
        monkeypatch.setattr(
            "charcoal.config.continuation_config.get_continuation_config_path",
            lambda: continuation_config_path,
        )

        config = ContinuationConfig.load()
        config.set_continuation("rebase", ["--continue"])

        assert continuation_config_path.exists()

        config.clear()

        assert not continuation_config_path.exists()


class TestContinuationConfigPersistence:
    """Test continuation configuration persistence."""

    def test_continuation_persists_across_loads(self, continuation_config_path, monkeypatch):
        """Test that continuation state persists across loads."""
        monkeypatch.setattr(
            "charcoal.config.continuation_config.get_continuation_config_path",
            lambda: continuation_config_path,
        )

        config1 = ContinuationConfig.load()
        config1.set_continuation("rebase", ["--continue"], {"branch": "feature"})

        # Reload config
        config2 = ContinuationConfig.load_if_exists()

        assert config2 is not None
        assert config2.get_command() == "rebase"
        assert config2.get_args() == ["--continue"]
        assert config2.get_state("branch") == "feature"

    def test_file_removed_when_empty(self, continuation_config_path, monkeypatch):
        """Test that file is removed when continuation is cleared."""
        monkeypatch.setattr(
            "charcoal.config.continuation_config.get_continuation_config_path",
            lambda: continuation_config_path,
        )

        config = ContinuationConfig.load()
        config.set_continuation("rebase", ["--continue"])

        assert continuation_config_path.exists()

        # Clear and save
        config.clear()

        assert not continuation_config_path.exists()


class TestContinuationConfigComplexState:
    """Test complex state handling."""

    def test_complex_state_object(self, continuation_config_path, monkeypatch):
        """Test storing complex state objects."""
        monkeypatch.setattr(
            "charcoal.config.continuation_config.get_continuation_config_path",
            lambda: continuation_config_path,
        )

        config = ContinuationConfig.load()
        state = {
            "branch": "feature",
            "commits": ["abc123", "def456"],
            "metadata": {"author": "test", "date": "2024-01-01"},
        }
        config.set_continuation("complex", [], state)

        # Reload and verify
        config2 = ContinuationConfig.load()

        assert config2.get_state("commits") == ["abc123", "def456"]
        assert config2.get_state("metadata") == {"author": "test", "date": "2024-01-01"}
