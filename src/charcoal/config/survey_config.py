"""Survey configuration management for Charcoal."""

from typing import Optional

from pydantic import BaseModel, Field

from charcoal.config.base import ConfigFactory


class SurveyResponse(BaseModel):
    """A survey response entry."""

    question: str
    answer: str


class SurveyResponses(BaseModel):
    """Complete survey responses."""

    timestamp: int
    responses: list[SurveyResponse]
    exited_early: bool = Field(alias="exitedEarly")

    class Config:
        populate_by_name = True


class SurveyConfigData(BaseModel):
    """Schema for survey configuration."""

    responses: Optional[SurveyResponses] = None
    posting_response: bool = Field(False, alias="postingResponse")

    class Config:
        populate_by_name = True


class SurveyConfigHelpers:
    """Helper functions for survey configuration."""

    def __init__(self, data: SurveyConfigData, update_fn):
        """Initialize with config data."""
        self.data = data
        self.update_fn = update_fn

    def set_survey_responses(self, responses: SurveyResponses) -> None:
        """Set the survey responses."""
        def mutator(data):
            data.responses = responses
        self.update_fn(mutator)

    def has_survey_response(self) -> bool:
        """Check if survey responses have been submitted."""
        return self.data.responses is not None

    def clear_prior_survey_responses(self) -> None:
        """Clear prior survey responses."""
        def mutator(data):
            data.responses = None
        self.update_fn(mutator)


def create_survey_config_factory() -> ConfigFactory[SurveyConfigData, SurveyConfigHelpers]:
    """Create a factory for survey configuration."""
    update_fn_holder = {}

    def helper_factory(data: SurveyConfigData):
        def get_update_fn():
            if "update_fn" in update_fn_holder:
                return update_fn_holder["update_fn"]
            return lambda mutator: None

        return SurveyConfigHelpers(data, get_update_fn)

    factory = ConfigFactory(
        model_class=SurveyConfigData,
        default_locations=[
            (".graphite_beta_survey", "HOME"),
        ],
        initialize=lambda: {"responses": None, "posting_response": False},
        helper_functions=helper_factory,
        remove_if_empty=False,
        remove_if_invalid=False,
    )

    original_load = factory.load

    def patched_load(override_path=None):
        config = original_load(override_path)
        update_fn_holder["update_fn"] = config._update_fn_ref
        return config

    factory.load = patched_load

    return factory


# Global factory instance
survey_config_factory = create_survey_config_factory()
