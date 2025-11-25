"""Survey responses configuration for Charcoal."""

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from .base import SpiffyConfig


class QuestionAnswer(BaseModel):
    """A single survey question and answer pair."""

    question: str
    answer: str


class SurveyResponse(BaseModel):
    """Survey response data."""

    model_config = ConfigDict(populate_by_name=True)

    timestamp: int
    responses: list[QuestionAnswer]
    exited_early: bool = Field(False, alias="exitedEarly")


class SurveyConfigModel(BaseModel):
    """Schema for survey responses configuration file (~/.graphite_beta_survey).

    This configuration tracks survey responses for beta features.
    """

    model_config = ConfigDict(populate_by_name=True)

    responses: SurveyResponse | None = None
    posting_response: bool = Field(False, alias="postingResponse")


class SurveyConfig:
    """Survey configuration manager with helper methods.

    This class wraps SpiffyConfig and provides convenient methods for managing
    survey responses.
    """

    def __init__(self, path_override: str | None = None):
        """Initialize survey configuration.

        Args:
            path_override: Optional absolute path override for config location.
        """
        self._config = SpiffyConfig.load(
            model_class=SurveyConfigModel,
            locations=[(".graphite_beta_survey", "USER_HOME")],
            initialize_fn=lambda: {"responses": None, "posting_response": False},
            path_override=path_override,
            remove_if_empty=False,
            remove_if_invalid=False,
        )

    @property
    def data(self) -> SurveyConfigModel:
        """Get the underlying configuration model."""
        return self._config.data

    @property
    def path(self):
        """Get the path to the configuration file."""
        return self._config.path

    def update(self, mutator):
        """Update configuration and persist to disk."""
        self._config.update(mutator)

    def delete(self):
        """Delete the configuration file."""
        self._config.delete()

    def set_survey_responses(self, responses: SurveyResponse) -> None:
        """Set survey responses.

        Args:
            responses: The survey response data to store.
        """
        self.update(lambda data: setattr(data, "responses", responses))

    def has_survey_response(self) -> bool:
        """Check if survey responses have been recorded.

        Returns:
            True if responses exist, False otherwise.
        """
        return self.data.responses is not None

    def clear_prior_survey_responses(self) -> None:
        """Clear previously recorded survey responses."""
        self.update(lambda data: setattr(data, "responses", None))

    @classmethod
    def load(cls, path_override: str | None = None) -> "SurveyConfig":
        """Load survey configuration, creating with defaults if it doesn't exist.

        Args:
            path_override: Optional absolute path override for config location.

        Returns:
            SurveyConfig instance.
        """
        return cls(path_override=path_override)

    @classmethod
    def load_if_exists(
        cls, path_override: str | None = None
    ) -> Optional["SurveyConfig"]:
        """Load survey configuration only if the file exists.

        Args:
            path_override: Optional absolute path override for config location.

        Returns:
            SurveyConfig instance if file exists, None otherwise.
        """
        config = SpiffyConfig.load_if_exists(
            model_class=SurveyConfigModel,
            locations=[(".graphite_beta_survey", "USER_HOME")],
            initialize_fn=lambda: {"responses": None, "posting_response": False},
            path_override=path_override,
            remove_if_empty=False,
            remove_if_invalid=False,
        )
        if config is None:
            return None

        # Create a SurveyConfig instance and inject the loaded SpiffyConfig
        instance = cls.__new__(cls)
        instance._config = config
        return instance
