"""Configuration management for Charcoal.

This module implements the "Spiffy" configuration pattern from the TypeScript codebase,
providing type-safe, validated, and atomically-persisted configuration files.
"""

from charcoal.config.continuation_config import ContinuationConfig
from charcoal.config.repo_config import RepoConfig
from charcoal.config.survey_config import SurveyConfig
from charcoal.config.upgrade_message_config import UpgradeMessageConfig
from charcoal.config.user_config import UserConfig

__all__ = [
    "UserConfig",
    "RepoConfig",
    "SurveyConfig",
    "UpgradeMessageConfig",
    "ContinuationConfig",
]
