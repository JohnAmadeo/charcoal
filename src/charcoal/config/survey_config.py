"""Survey responses configuration for Charcoal."""

from typing import Optional

from pydantic import BaseModel

from .base import DefaultLocation, SpiffyConfig


class SurveyQuestionAnswer(BaseModel):
    """A single survey question and answer pair."""
    question: str
    answer: str


class SurveyResponse(BaseModel):
    """Survey response data."""
    timestamp: int
    responses: list[SurveyQuestionAnswer]
    exited_early: bool = False


class SurveyConfigData(BaseModel):
    """Schema for survey configuration data."""
    responses: Optional[SurveyResponse] = None
    posting_response: bool = False


class SurveyConfig(SpiffyConfig[SurveyConfigData]):
    """Survey responses configuration manager."""

    def __init__(self):
        """Initialize survey configuration."""
        super().__init__(
            model_class=SurveyConfigData,
            default_locations=[
                DefaultLocation(
                    relative_path=".graphite_beta_survey",
                    relative_to="USER_HOME"
                )
            ],
            remove_if_empty=False,
            remove_if_invalid=False,
        )

    def set_survey_responses(self, responses: SurveyResponse) -> None:
        """
        Set the survey responses.

        Args:
            responses: Survey response data
        """
        def mutator(data: SurveyConfigData) -> None:
            data.responses = responses
        self.update(mutator)

    def has_survey_response(self) -> bool:
        """
        Check if survey responses exist.

        Returns:
            True if responses exist, False otherwise
        """
        return self.data.responses is not None

    def clear_prior_survey_responses(self) -> None:
        """Clear any prior survey responses."""
        def mutator(data: SurveyConfigData) -> None:
            data.responses = None
        self.update(mutator)


def load_survey_config(path_override: Optional[str] = None) -> SurveyConfig:
    """
    Load the survey configuration.

    Args:
        path_override: Optional path override

    Returns:
        Loaded SurveyConfig instance
    """
    config = SurveyConfig()
    config.load(path_override)
    return config


def load_survey_config_if_exists(path_override: Optional[str] = None) -> Optional[SurveyConfig]:
    """
    Load the survey configuration if it exists.

    Args:
        path_override: Optional path override

    Returns:
        Loaded SurveyConfig instance, or None if file doesn't exist
    """
    config = SurveyConfig()
    return config.load_if_exists(path_override)
