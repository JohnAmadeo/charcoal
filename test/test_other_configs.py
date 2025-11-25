"""Tests for survey, upgrade message, and continuation configs."""

import json

from charcoal.config.continuation_config import ContinuationConfig
from charcoal.config.survey_config import QuestionAnswer, SurveyConfig, SurveyResponse
from charcoal.config.upgrade_message_config import UpgradeMessage, UpgradeMessageConfig


def test_survey_config_basic(tmp_path):
    """Test basic survey config operations."""
    config_path = tmp_path / ".graphite_beta_survey"

    config = SurveyConfig.load(path_override=str(config_path))

    # Initially no response
    assert config.has_survey_response() is False
    assert config.data.posting_response is False

    # Set a response
    response = SurveyResponse(
        timestamp=1234567890,
        responses=[
            QuestionAnswer(question="How do you like it?", answer="Great!"),
            QuestionAnswer(question="Would you recommend?", answer="Yes"),
        ],
        exited_early=False,
    )
    config.set_survey_responses(response)

    assert config.has_survey_response() is True
    assert config.data.responses.timestamp == 1234567890
    assert len(config.data.responses.responses) == 2

    # Clear responses
    config.clear_prior_survey_responses()
    assert config.has_survey_response() is False


def test_survey_config_load_if_exists(tmp_path):
    """Test survey config load_if_exists."""
    config_path = tmp_path / ".graphite_beta_survey"

    # Should return None when not exists
    config = SurveyConfig.load_if_exists(path_override=str(config_path))
    assert config is None

    # Create the file
    config_path.write_text(
        json.dumps(
            {
                "responses": {
                    "timestamp": 123,
                    "responses": [{"question": "Q1", "answer": "A1"}],
                    "exited_early": False,
                },
                "posting_response": False,
            }
        )
    )

    # Should return config when exists
    config = SurveyConfig.load_if_exists(path_override=str(config_path))
    assert config is not None
    assert config.data.responses.timestamp == 123


def test_upgrade_message_config_basic(tmp_path):
    """Test basic upgrade message config operations."""
    config_path = tmp_path / ".graphite_upgrade_message"

    config = UpgradeMessageConfig.load(path_override=str(config_path))

    # Initially no message
    assert config.data.message is None

    # Set a message
    config.update(
        lambda data: setattr(
            data,
            "message",
            UpgradeMessage(contents="New version available!", cli_version="2.0.0"),
        )
    )

    assert config.data.message.contents == "New version available!"
    assert config.data.message.cli_version == "2.0.0"


def test_upgrade_message_config_remove_if_empty(tmp_path):
    """Test that upgrade message config is removed when empty."""
    config_path = tmp_path / ".graphite_upgrade_message"

    config = UpgradeMessageConfig.load(path_override=str(config_path))

    # Set a message
    config.update(
        lambda data: setattr(
            data,
            "message",
            UpgradeMessage(contents="Update!", cli_version="1.0.0"),
        )
    )

    # File should exist
    assert config_path.exists()

    # Clear the message
    config.update(lambda data: setattr(data, "message", None))

    # File should be removed (remove_if_empty=True)
    assert not config_path.exists()


def test_continuation_config_basic(tmp_path):
    """Test basic continuation config operations."""
    config_path = tmp_path / ".gtcontinue"

    config = ContinuationConfig.load(path_override=str(config_path))

    # Initially empty
    assert config.data.branches_to_sync == []
    assert config.data.branches_to_restack == []
    assert config.data.current_branch_override is None

    # Set some data
    config.update(
        lambda data: setattr(data, "branches_to_sync", ["branch1", "branch2"])
    )
    config.update(
        lambda data: setattr(data, "branches_to_restack", ["branch3"])
    )
    config.update(lambda data: setattr(data, "current_branch_override", "main"))

    assert config.data.branches_to_sync == ["branch1", "branch2"]
    assert config.data.branches_to_restack == ["branch3"]
    assert config.data.current_branch_override == "main"


def test_continuation_config_remove_if_empty(tmp_path):
    """Test that continuation config is removed when empty."""
    config_path = tmp_path / ".gtcontinue"

    config = ContinuationConfig.load(path_override=str(config_path))

    # Set some data
    config.update(lambda data: setattr(data, "branches_to_sync", ["branch1"]))

    # File should exist
    assert config_path.exists()

    # Clear the data
    config.update(lambda data: setattr(data, "branches_to_sync", []))

    # File should be removed (remove_if_empty=True)
    assert not config_path.exists()


def test_continuation_config_remove_if_invalid(tmp_path):
    """Test that invalid continuation config is removed and reinitialized."""
    config_path = tmp_path / ".gtcontinue"

    # Create an invalid config file
    config_path.write_text("not valid json")

    # Should load with defaults (remove_if_invalid=True)
    config = ContinuationConfig.load(path_override=str(config_path))

    assert config.data.branches_to_sync == []
    assert config.data.branches_to_restack == []


def test_continuation_config_load_if_exists(tmp_path):
    """Test continuation config load_if_exists."""
    config_path = tmp_path / ".gtcontinue"

    # Should return None when not exists
    config = ContinuationConfig.load_if_exists(path_override=str(config_path))
    assert config is None

    # Create the file
    config_path.write_text(
        json.dumps(
            {
                "branches_to_sync": ["br1"],
                "branches_to_restack": ["br2"],
                "current_branch_override": "main",
                "rebased_branch_base": "abc123",
            }
        )
    )

    # Should return config when exists
    config = ContinuationConfig.load_if_exists(path_override=str(config_path))
    assert config is not None
    assert config.data.branches_to_sync == ["br1"]
    assert config.data.rebased_branch_base == "abc123"
