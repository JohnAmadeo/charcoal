"""Survey responses configuration for Charcoal."""

from pydantic import BaseModel, Field

from charcoal.config.base import SpiffyConfig


class SurveyAnswer(BaseModel):
    """A single survey question and answer pair."""

    question: str
    answer: str


class SurveyResponse(BaseModel):
    """Complete survey response data."""

    timestamp: int
    responses: list[SurveyAnswer]
    exited_early: bool = Field(alias="exitedEarly")

    model_config = {"populate_by_name": True}


class SurveyConfigData(BaseModel):
    """Survey configuration data model."""

    responses: SurveyResponse | None = None
    posting_response: bool = Field(default=False, alias="postingResponse")

    model_config = {"populate_by_name": True}


class SurveyConfig(SpiffyConfig[SurveyConfigData]):
    """Survey configuration with helper methods."""

    def set_survey_responses(self, responses: SurveyResponse) -> None:
        """Set survey responses.

        Args:
            responses: The survey response data.
        """
        self.update(lambda data: setattr(data, "responses", responses))

    def has_survey_response(self) -> bool:
        """Check if survey responses exist.

        Returns:
            True if responses are present.
        """
        return self.data.responses is not None

    def clear_prior_survey_responses(self) -> None:
        """Clear any previously stored survey responses."""
        self.update(lambda data: setattr(data, "responses", None))

    @classmethod
    def load(cls, override_path: str | None = None) -> "SurveyConfig":
        """Load survey configuration from disk or initialize with defaults.

        Args:
            override_path: Optional path override.

        Returns:
            A SurveyConfig instance.
        """
        spf = super().load(
            model_class=SurveyConfigData,
            initialize=lambda: {"postingResponse": False},
            default_locations=[(".graphite_beta_survey", "USER_HOME")],
            override_path=override_path,
            remove_if_empty=False,
            remove_if_invalid=False,
        )
        return cls(
            data=spf.data,
            path=spf.path,
            model_class=SurveyConfigData,
            remove_if_empty=False,
        )

    @classmethod
    def load_if_exists(cls, override_path: str | None = None) -> "SurveyConfig | None":
        """Load survey configuration only if it exists.

        Args:
            override_path: Optional path override.

        Returns:
            A SurveyConfig instance if the file exists, None otherwise.
        """
        spf = super().load_if_exists(
            model_class=SurveyConfigData,
            initialize=lambda: {"postingResponse": False},
            default_locations=[(".graphite_beta_survey", "USER_HOME")],
            override_path=override_path,
            remove_if_empty=False,
            remove_if_invalid=False,
        )
        if spf is None:
            return None
        return cls(
            data=spf.data,
            path=spf.path,
            model_class=SurveyConfigData,
            remove_if_empty=False,
        )
