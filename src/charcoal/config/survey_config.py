"""Survey responses configuration for Charcoal."""

from typing import Optional

from pydantic import BaseModel

from .base import SpiffyConfig


class SurveyQuestionAnswer(BaseModel):
    """A single question-answer pair in a survey."""

    question: str
    answer: str


class SurveyResponse(BaseModel):
    """Survey response data."""

    timestamp: int
    responses: list[SurveyQuestionAnswer]
    exited_early: bool = False

    model_config = {"populate_by_name": True}


class SurveyConfigData(BaseModel):
    """Schema for survey configuration data."""

    responses: Optional[SurveyResponse] = None
    posting_response: bool = False

    model_config = {"populate_by_name": True}


class SurveyConfig(SpiffyConfig[SurveyConfigData]):
    """Survey responses configuration manager."""

    @classmethod
    def load(
        cls,
        path_override: Optional[str] = None,
    ) -> "SurveyConfig":
        """
        Load survey config from disk or initialize with defaults.

        Args:
            path_override: Optional absolute path override

        Returns:
            A SurveyConfig instance
        """
        return super().load(
            model_class=SurveyConfigData,
            default_locations=[(".graphite_beta_survey", "USER_HOME")],
            initialize=lambda: {"responses": None, "posting_response": False},
            path_override=path_override,
            remove_if_empty=False,
            remove_if_invalid=False,
        )

    @classmethod
    def load_if_exists(
        cls,
        path_override: Optional[str] = None,
    ) -> Optional["SurveyConfig"]:
        """
        Load survey config from disk only if it exists.

        Args:
            path_override: Optional absolute path override

        Returns:
            A SurveyConfig instance if the file exists, None otherwise
        """
        return super().load_if_exists(
            model_class=SurveyConfigData,
            default_locations=[(".graphite_beta_survey", "USER_HOME")],
            initialize=lambda: {"responses": None, "posting_response": False},
            path_override=path_override,
            remove_if_empty=False,
            remove_if_invalid=False,
        )

    def set_survey_responses(self, responses: SurveyResponse) -> None:
        """Set the survey responses."""
        self.update(lambda data: setattr(data, "responses", responses))

    def has_survey_response(self) -> bool:
        """Check if survey responses exist."""
        return self.data.responses is not None

    def clear_prior_survey_responses(self) -> None:
        """Clear any prior survey responses."""
        self.update(lambda data: setattr(data, "responses", None))
