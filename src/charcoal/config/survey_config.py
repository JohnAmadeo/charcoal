"""Survey responses configuration for Charcoal."""


from pydantic import BaseModel

from charcoal.config.base import SpiffyConfig
from charcoal.utils.paths import get_survey_config_path


class SurveyConfigData(BaseModel):
    """Pydantic model for survey responses data."""

    # Survey response tracking
    survey_completed: bool | None = None
    survey_declined: bool | None = None
    survey_date: str | None = None


class SurveyConfig(SpiffyConfig[SurveyConfigData]):
    """Survey responses configuration manager.

    Manages survey response tracking stored in ~/.graphite_beta_survey
    """

    model_class = SurveyConfigData
    file_path = get_survey_config_path()
    remove_if_empty = True  # Remove when empty
    remove_if_invalid = True  # Remove and reset on validation errors

    @classmethod
    def get_default_data(cls) -> SurveyConfigData:
        """Get default survey configuration.

        Returns:
            SurveyConfigData with no responses.
        """
        return SurveyConfigData()

    def has_completed_survey(self) -> bool:
        """Check if the user has completed the survey.

        Returns:
            True if the survey has been completed, False otherwise.
        """
        return self.data.survey_completed or False

    def has_declined_survey(self) -> bool:
        """Check if the user has declined the survey.

        Returns:
            True if the survey has been declined, False otherwise.
        """
        return self.data.survey_declined or False

    def should_show_survey(self) -> bool:
        """Check if the survey should be shown to the user.

        Returns:
            True if the survey should be shown, False otherwise.
        """
        return not (self.has_completed_survey() or self.has_declined_survey())

    def mark_completed(self, date: str) -> None:
        """Mark the survey as completed.

        Args:
            date: ISO date string when the survey was completed.
        """
        self.update(survey_completed=True, survey_date=date)

    def mark_declined(self, date: str) -> None:
        """Mark the survey as declined.

        Args:
            date: ISO date string when the survey was declined.
        """
        self.update(survey_declined=True, survey_date=date)
