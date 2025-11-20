"""Survey responses configuration management."""

from typing import Optional

from pydantic import BaseModel, Field

from charcoal.config.base import SpiffyConfig


class SurveyResponse(BaseModel):
    """Survey question and answer pair."""

    question: str
    answer: str


class SurveyResponseData(BaseModel):
    """Survey response data with metadata."""

    timestamp: int
    responses: list[SurveyResponse]
    exited_early: bool = Field(alias="exitedEarly")

    class Config:
        populate_by_name = True


class SurveyConfigData(BaseModel):
    """Survey configuration data model."""

    responses: Optional[SurveyResponseData] = None
    posting_response: bool = Field(default=False, alias="postingResponse")

    class Config:
        populate_by_name = True


class SurveyConfig:
    """Survey configuration management with helper methods.

    This wraps a SpiffyConfig instance and provides convenient helper methods
    for tracking user survey responses.
    """

    def __init__(self, config: SpiffyConfig[SurveyConfigData]):
        """Initialize SurveyConfig wrapper.

        Args:
            config: The underlying SpiffyConfig instance.
        """
        self._config = config

    @property
    def data(self) -> SurveyConfigData:
        """Get the current configuration data."""
        return self._config.data

    @property
    def path(self) -> str:
        """Get the path to the configuration file."""
        return str(self._config.path)

    def update(self, mutator):
        """Update the configuration data.

        Args:
            mutator: Function that modifies the data model.
        """
        self._config.update(mutator)

    def delete(self):
        """Delete the configuration file."""
        self._config.delete()

    def set_survey_responses(self, responses: SurveyResponseData) -> None:
        """Set the survey responses.

        Args:
            responses: The survey response data to store.
        """
        self.update(lambda data: setattr(data, "responses", responses))

    def has_survey_response(self) -> bool:
        """Check if survey responses exist.

        Returns:
            True if responses have been recorded.
        """
        return self.data.responses is not None

    def clear_prior_survey_responses(self) -> None:
        """Clear prior survey responses to re-enable the survey."""
        self.update(lambda data: setattr(data, "responses", None))

    @classmethod
    def load(cls, override_path: Optional[str] = None) -> "SurveyConfig":
        """Load survey configuration from disk or create with defaults.

        Args:
            override_path: Optional override path.

        Returns:
            A SurveyConfig instance.
        """
        config = SpiffyConfig.load(
            model_class=SurveyConfigData,
            locations=[(".graphite_beta_survey", "USER_HOME")],
            default_factory=lambda: {"postingResponse": False},
            override_path=override_path,
            remove_if_empty=False,
            remove_if_invalid=False,
        )
        return cls(config)

    @classmethod
    def load_if_exists(cls, override_path: Optional[str] = None) -> Optional["SurveyConfig"]:
        """Load survey configuration only if it exists.

        Args:
            override_path: Optional override path.

        Returns:
            A SurveyConfig instance if the file exists, None otherwise.
        """
        config = SpiffyConfig.load_if_exists(
            model_class=SurveyConfigData,
            locations=[(".graphite_beta_survey", "USER_HOME")],
            default_factory=lambda: {"postingResponse": False},
            override_path=override_path,
            remove_if_empty=False,
            remove_if_invalid=False,
        )
        return cls(config) if config else None
