"""Configuration management for Charcoal.

This module implements the Spiffy pattern for managing JSON-based configuration
files with schema validation, atomic writes, and default value handling.
"""

from charcoal.config.base import ConfigValidationError, SpiffyConfig
from charcoal.config.continuation_config import ContinuationConfig, ContinuationConfigData
from charcoal.config.repo_config import GitHubInfo, RepoConfig, RepoConfigData
from charcoal.config.survey_config import (
    SurveyAnswer,
    SurveyConfig,
    SurveyConfigData,
    SurveyResponse,
)
from charcoal.config.upgrade_message_config import (
    UpgradeMessage,
    UpgradeMessageConfig,
    UpgradeMessageConfigData,
)
from charcoal.config.user_config import (
    AlternativeProfile,
    GTIConfig,
    UserConfig,
    UserConfigData,
)

__all__ = [
    # Base
    "SpiffyConfig",
    "ConfigValidationError",
    # User config
    "UserConfig",
    "UserConfigData",
    "AlternativeProfile",
    "GTIConfig",
    # Repo config
    "RepoConfig",
    "RepoConfigData",
    "GitHubInfo",
    # Survey config
    "SurveyConfig",
    "SurveyConfigData",
    "SurveyResponse",
    "SurveyAnswer",
    # Upgrade message config
    "UpgradeMessageConfig",
    "UpgradeMessageConfigData",
    "UpgradeMessage",
    # Continuation config
    "ContinuationConfig",
    "ContinuationConfigData",
]
