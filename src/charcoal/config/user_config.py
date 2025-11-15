"""User configuration for Charcoal."""

import os

from pydantic import BaseModel, Field

from charcoal.config.base import SpiffyConfig
from charcoal.utils.paths import get_user_config_path


class UserConfigData(BaseModel):
    """Pydantic model for user configuration data."""

    # Editor settings
    editor: str | None = None
    pager: str | None = None

    # Interactive mode settings
    interactive_mode: bool | None = None

    # Message settings
    tips: bool | None = None
    branchdate: bool | None = None

    # Authentication
    auth_token: str | None = None

    # Server settings
    api_server_url: str | None = None
    webapp_url: str | None = None

    # Experimental features
    experimental_features: dict[str, bool] | None = Field(default_factory=dict)

    # Ignore branch patterns
    ignore_branches: list[str] = Field(default_factory=list)

    # Profiles (for different git configurations)
    profiles: dict[str, "UserConfigData"] = Field(default_factory=dict)


class UserConfig(SpiffyConfig[UserConfigData]):
    """User configuration manager.

    Manages global user settings stored in ~/.graphite_user_config
    Supports environment variable override via GRAPHITE_USER_CONFIG_PATH.
    """

    model_class = UserConfigData
    file_path = get_user_config_path()
    remove_if_empty = False
    remove_if_invalid = False

    @classmethod
    def get_default_data(cls) -> UserConfigData:
        """Get default user configuration.

        Returns:
            UserConfigData with sensible defaults.
        """
        return UserConfigData(
            tips=True,
            branchdate=False,
        )

    def get_editor(self) -> str:
        """Get the editor to use.

        Checks in order:
        1. User config editor field
        2. EDITOR environment variable
        3. VISUAL environment variable
        4. Default to 'vi'

        Returns:
            The editor command to use.
        """
        if self.data.editor:
            return self.data.editor

        if editor := os.environ.get("EDITOR"):
            return editor

        if visual := os.environ.get("VISUAL"):
            return visual

        return "vi"

    def get_pager(self) -> str:
        """Get the pager to use.

        Checks in order:
        1. User config pager field
        2. PAGER environment variable
        3. Default to 'less'

        Returns:
            The pager command to use.
        """
        if self.data.pager:
            return self.data.pager

        if pager := os.environ.get("PAGER"):
            return pager

        return "less"

    def get_api_server_url(self) -> str:
        """Get the API server URL.

        Returns:
            The API server URL, or default to graphite production server.
        """
        return self.data.api_server_url or "https://api.graphite.dev"

    def get_webapp_url(self) -> str:
        """Get the webapp URL.

        Returns:
            The webapp URL, or default to graphite production webapp.
        """
        return self.data.webapp_url or "https://app.graphite.dev"

    def is_interactive_mode(self) -> bool:
        """Check if interactive mode is enabled.

        Returns:
            True if interactive mode is enabled, False otherwise.
        """
        return self.data.interactive_mode if self.data.interactive_mode is not None else True

    def should_show_tips(self) -> bool:
        """Check if tips should be shown.

        Returns:
            True if tips should be shown, False otherwise.
        """
        return self.data.tips if self.data.tips is not None else True

    def should_show_branchdate(self) -> bool:
        """Check if branch dates should be shown.

        Returns:
            True if branch dates should be shown, False otherwise.
        """
        return self.data.branchdate if self.data.branchdate is not None else False

    def is_feature_enabled(self, feature_name: str) -> bool:
        """Check if an experimental feature is enabled.

        Args:
            feature_name: The name of the feature to check.

        Returns:
            True if the feature is enabled, False otherwise.
        """
        if not self.data.experimental_features:
            return False
        return self.data.experimental_features.get(feature_name, False)

    def enable_feature(self, feature_name: str) -> None:
        """Enable an experimental feature.

        Args:
            feature_name: The name of the feature to enable.
        """
        if not self.data.experimental_features:
            self.data.experimental_features = {}
        self.data.experimental_features[feature_name] = True
        self.save()

    def disable_feature(self, feature_name: str) -> None:
        """Disable an experimental feature.

        Args:
            feature_name: The name of the feature to disable.
        """
        if not self.data.experimental_features:
            return
        self.data.experimental_features[feature_name] = False
        self.save()
