"""Base configuration class implementing the Spiffy pattern."""

import json
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ValidationError

from charcoal.utils.paths import find_existing_config_path

# Generic type variable for the pydantic model
TData = TypeVar("TData", bound=BaseModel)


class ConfigValidationError(Exception):
    """Raised when configuration data fails validation."""

    pass


class SpiffyConfig(Generic[TData]):
    """Base configuration class with persistence logic.

    This implements the Spiffy pattern from the TypeScript codebase:
    - Atomic file writes (write to temp file, then rename)
    - File permissions (0o600 for sensitive configs)
    - Default value initialization
    - Validation via pydantic models
    - Optional removal when empty

    Type Parameters:
        TData: The pydantic model type for the configuration data.
    """

    def __init__(
        self,
        data: TData,
        path: Path,
        model_class: type[TData],
        remove_if_empty: bool = False,
    ):
        """Initialize a config instance.

        Args:
            data: The configuration data model.
            path: Path to the configuration file.
            model_class: The pydantic model class for validation.
            remove_if_empty: Whether to delete the file when empty.
        """
        self._data = data
        self._path = path
        self._model_class = model_class
        self._remove_if_empty = remove_if_empty

    @property
    def data(self) -> TData:
        """Get the configuration data (read-only)."""
        return self._data

    @property
    def path(self) -> Path:
        """Get the configuration file path."""
        return self._path

    def update(self, mutator: Callable[[TData], None]) -> None:
        """Update the configuration data and persist to disk.

        This method applies the mutator function to the data model,
        then atomically writes the updated data to disk.

        Args:
            mutator: A function that mutates the data model in-place.
        """
        # Apply the mutation
        mutator(self._data)

        # Check if we should remove because empty
        should_remove = self._remove_if_empty and self._is_empty()

        if should_remove:
            self.delete()
        else:
            self._write_to_disk()

    def delete(self) -> None:
        """Delete the configuration file if it exists."""
        if self._path.exists():
            self._path.unlink()

    def _is_empty(self) -> bool:
        """Check if the configuration is empty (equivalent to {})."""
        # Serialize to dict and check if it's empty or only has None/default values
        data_dict = self._data.model_dump(exclude_none=True)
        return len(data_dict) == 0

    def _write_to_disk(self) -> None:
        """Write the configuration to disk atomically with proper permissions."""
        # Ensure parent directory exists
        self._path.parent.mkdir(parents=True, exist_ok=True)

        # Serialize to JSON with pretty formatting (2-space indent)
        # Use by_alias=True to serialize with field aliases (e.g., isGithubIntegrationEnabled)
        json_content = json.dumps(
            self._data.model_dump(mode="json", exclude_none=True, by_alias=True),
            indent=2,
            sort_keys=False,
        )

        # Atomic write: write to temp file, then rename
        # This prevents corruption if interrupted mid-write
        temp_fd, temp_path = tempfile.mkstemp(
            dir=self._path.parent,
            prefix=f".{self._path.name}.tmp",
        )

        try:
            # Write content to temp file
            with open(temp_fd, "w", encoding="utf-8") as f:
                f.write(json_content)
                f.write("\n")  # Trailing newline

            # Set permissions to 0o600 (owner read/write only)
            Path(temp_path).chmod(0o600)

            # Atomic rename
            Path(temp_path).rename(self._path)

        except Exception:
            # Clean up temp file on error
            try:
                Path(temp_path).unlink()
            except FileNotFoundError:
                pass
            raise

    @classmethod
    def load(
        cls,
        model_class: type[TData],
        initialize: Callable[[], dict[str, Any]],
        default_locations: list[tuple[str, Literal["USER_HOME", "REPO"]]],
        override_path: str | None = None,
        remove_if_empty: bool = False,
        remove_if_invalid: bool = False,
    ) -> "SpiffyConfig[TData]":
        """Load configuration from disk or initialize with defaults.

        This method:
        1. Determines the config file path (override or first existing default)
        2. Reads and validates the file, or initializes with defaults
        3. Returns a SpiffyConfig instance

        Args:
            model_class: The pydantic model class for the config data.
            initialize: Function that returns the default config dict.
            default_locations: List of (relative_path, relative_to) tuples.
            override_path: Optional environment variable override path.
            remove_if_empty: Whether to delete the file when empty.
            remove_if_invalid: Whether to delete and reinitialize invalid files.

        Returns:
            A SpiffyConfig instance with loaded or initialized data.

        Raises:
            ConfigValidationError: If the file is invalid and remove_if_invalid is False.
        """
        # Determine the file path
        file_path = find_existing_config_path(default_locations, override_path)

        # Track if file existed before loading
        file_existed = file_path.exists()

        # Read or initialize the data
        data, was_recovered = cls._read_or_init(
            file_path=file_path,
            model_class=model_class,
            initialize=initialize,
            remove_if_invalid=remove_if_invalid,
        )

        # Create the config instance
        config = cls(
            data=data,
            path=file_path,
            model_class=model_class,
            remove_if_empty=remove_if_empty,
        )

        # If file didn't exist OR was recovered from invalid data, persist to disk
        if not file_existed or was_recovered:
            config._write_to_disk()

        return config

    @classmethod
    def load_if_exists(
        cls,
        model_class: type[TData],
        initialize: Callable[[], dict[str, Any]],
        default_locations: list[tuple[str, Literal["USER_HOME", "REPO"]]],
        override_path: str | None = None,
        remove_if_empty: bool = False,
        remove_if_invalid: bool = False,
    ) -> "SpiffyConfig[TData] | None":
        """Load configuration only if the file exists.

        Returns None if no config file exists at any of the default locations.

        Args:
            model_class: The pydantic model class for the config data.
            initialize: Function that returns the default config dict.
            default_locations: List of (relative_path, relative_to) tuples.
            override_path: Optional environment variable override path.
            remove_if_empty: Whether to delete the file when empty.
            remove_if_invalid: Whether to delete and reinitialize invalid files.

        Returns:
            A SpiffyConfig instance if the file exists, None otherwise.
        """
        # Determine the file path
        file_path = find_existing_config_path(default_locations, override_path)

        # Check if file exists
        if not file_path.exists():
            return None

        # File exists, read and create instance
        # Don't call cls.load() as subclasses may override it with different signature
        data, was_recovered = cls._read_or_init(
            file_path=file_path,
            model_class=model_class,
            initialize=initialize,
            remove_if_invalid=remove_if_invalid,
        )

        config = cls(
            data=data,
            path=file_path,
            model_class=model_class,
            remove_if_empty=remove_if_empty,
        )

        # If was recovered from invalid data, persist to disk
        if was_recovered:
            config._write_to_disk()

        return config

    @classmethod
    def _read_or_init(
        cls,
        file_path: Path,
        model_class: type[TData],
        initialize: Callable[[], dict[str, Any]],
        remove_if_invalid: bool,
    ) -> tuple[TData, bool]:
        """Read config from file or initialize with defaults.

        Args:
            file_path: Path to the config file.
            model_class: The pydantic model class.
            initialize: Function that returns the default config dict.
            remove_if_invalid: Whether to delete and reinitialize invalid files.

        Returns:
            A tuple of (validated config data, was_recovered from invalid data).

        Raises:
            ConfigValidationError: If the file is invalid and remove_if_invalid is False.
        """
        file_exists = file_path.exists()
        was_recovered = False

        try:
            if file_exists:
                # Read and parse the file
                with open(file_path, encoding="utf-8") as f:
                    parsed_data = json.load(f)
            else:
                # Initialize with defaults
                parsed_data = initialize()

            # Validate with pydantic model
            validated_data = model_class.model_validate(parsed_data)
            return validated_data, was_recovered

        except (json.JSONDecodeError, ValidationError, OSError) as e:
            # Handle invalid data
            if remove_if_invalid:
                # Delete invalid file and reinitialize
                if file_path.exists():
                    file_path.unlink()
                was_recovered = True
                return model_class.model_validate(initialize()), was_recovered
            else:
                # Raise error with details
                raise ConfigValidationError(f"Malformed data at {file_path}: {e}") from e
