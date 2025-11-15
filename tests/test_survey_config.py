"""Tests for survey configuration."""

import pytest

from charcoal.config.survey_config import SurveyConfig


@pytest.fixture
def temp_config_dir(tmp_path, monkeypatch):
    """Create a temporary directory for config files."""
    monkeypatch.setenv("HOME", str(tmp_path))
    return tmp_path


@pytest.fixture
def survey_config_path(temp_config_dir):
    """Create a path for survey config."""
    return temp_config_dir / ".graphite_beta_survey"


class TestSurveyConfigBasics:
    """Test basic survey configuration operations."""

    def test_load_creates_empty_config(self, survey_config_path, monkeypatch):
        """Test that load() creates an empty survey config."""
        monkeypatch.setattr(
            "charcoal.config.survey_config.get_survey_config_path", lambda: survey_config_path
        )
        SurveyConfig.file_path = survey_config_path

        SurveyConfig.load()

        # Empty configs are removed, so file shouldn't exist
        assert not survey_config_path.exists()

    def test_should_show_survey_by_default(self, survey_config_path, monkeypatch):
        """Test that survey should be shown by default."""
        monkeypatch.setattr(
            "charcoal.config.survey_config.get_survey_config_path", lambda: survey_config_path
        )
        SurveyConfig.file_path = survey_config_path

        config = SurveyConfig.load()

        assert config.should_show_survey() is True

    def test_has_completed_survey_false_by_default(self, survey_config_path, monkeypatch):
        """Test that has_completed_survey() returns False by default."""
        monkeypatch.setattr(
            "charcoal.config.survey_config.get_survey_config_path", lambda: survey_config_path
        )
        SurveyConfig.file_path = survey_config_path

        config = SurveyConfig.load()

        assert config.has_completed_survey() is False

    def test_has_declined_survey_false_by_default(self, survey_config_path, monkeypatch):
        """Test that has_declined_survey() returns False by default."""
        monkeypatch.setattr(
            "charcoal.config.survey_config.get_survey_config_path", lambda: survey_config_path
        )
        SurveyConfig.file_path = survey_config_path

        config = SurveyConfig.load()

        assert config.has_declined_survey() is False


class TestSurveyConfigCompletion:
    """Test survey completion tracking."""

    def test_mark_completed(self, survey_config_path, monkeypatch):
        """Test marking survey as completed."""
        monkeypatch.setattr(
            "charcoal.config.survey_config.get_survey_config_path", lambda: survey_config_path
        )
        SurveyConfig.file_path = survey_config_path

        config = SurveyConfig.load()
        config.mark_completed("2024-01-01")

        assert config.has_completed_survey() is True
        assert config.data.survey_date == "2024-01-01"
        assert survey_config_path.exists()

    def test_should_not_show_survey_after_completion(self, survey_config_path, monkeypatch):
        """Test that survey should not be shown after completion."""
        monkeypatch.setattr(
            "charcoal.config.survey_config.get_survey_config_path", lambda: survey_config_path
        )
        SurveyConfig.file_path = survey_config_path

        config = SurveyConfig.load()
        config.mark_completed("2024-01-01")

        assert config.should_show_survey() is False

    def test_mark_declined(self, survey_config_path, monkeypatch):
        """Test marking survey as declined."""
        monkeypatch.setattr(
            "charcoal.config.survey_config.get_survey_config_path", lambda: survey_config_path
        )
        SurveyConfig.file_path = survey_config_path

        config = SurveyConfig.load()
        config.mark_declined("2024-01-15")

        assert config.has_declined_survey() is True
        assert config.data.survey_date == "2024-01-15"
        assert survey_config_path.exists()

    def test_should_not_show_survey_after_declined(self, survey_config_path, monkeypatch):
        """Test that survey should not be shown after being declined."""
        monkeypatch.setattr(
            "charcoal.config.survey_config.get_survey_config_path", lambda: survey_config_path
        )
        SurveyConfig.file_path = survey_config_path

        config = SurveyConfig.load()
        config.mark_declined("2024-01-15")

        assert config.should_show_survey() is False


class TestSurveyConfigPersistence:
    """Test survey configuration persistence."""

    def test_completion_persists_across_loads(self, survey_config_path, monkeypatch):
        """Test that completion persists across loads."""
        monkeypatch.setattr(
            "charcoal.config.survey_config.get_survey_config_path", lambda: survey_config_path
        )
        SurveyConfig.file_path = survey_config_path

        config1 = SurveyConfig.load()
        config1.mark_completed("2024-01-01")

        # Reload config
        config2 = SurveyConfig.load()

        assert config2.has_completed_survey() is True
        assert config2.should_show_survey() is False

    def test_declined_persists_across_loads(self, survey_config_path, monkeypatch):
        """Test that declined state persists across loads."""
        monkeypatch.setattr(
            "charcoal.config.survey_config.get_survey_config_path", lambda: survey_config_path
        )
        SurveyConfig.file_path = survey_config_path

        config1 = SurveyConfig.load()
        config1.mark_declined("2024-01-15")

        # Reload config
        config2 = SurveyConfig.load()

        assert config2.has_declined_survey() is True
        assert config2.should_show_survey() is False
