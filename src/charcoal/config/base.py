"""Base configuration class implementing the Spiffy pattern for persistent configs."""

import json
import os
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel, ValidationError

from ..utils.paths import find_config_path

# Type variable for the Pydantic model
TModel = TypeVar("TModel", bound=BaseModel)


class ConfigError(Exception):
    """Base exception for configuration errors."""

    pass


class ConfigValidationError(ConfigError):
    """Raised when configuration validation fails."""

    pass


class SpiffyConfig(Generic[TModel]):  # noqa: UP046
    """Base class for persistent configuration files using Pydantic models.

    This class implements the "Spiffy" pattern (Schematized Persisted Files)
    from the TypeScript codebase, adapted for Python with Pydantic.

    The class provides:
    - Loading from disk with validation
    - Default value initialization
    - Atomic file writes (temp file + rename)
    - File permissions (0o600 for sensitive configs)
    - Optional removal when empty
    - Schema validation via Pydantic models

    Attributes:
        _data: The underlying Pydantic model instance
        _path: Path to the configuration file
        _locations: List of (relative_path, relative_to) tuples for fallback
        _model_class: The Pydantic model class to use for validation
        _initialize_fn: Function to create default data
        _remove_if_empty: Whether to remove the file when empty
        _remove_if_invalid: Whether to remove and reinitialize if validation fails
    """

    def __init__(
        self,
        model_class: type[TModel],
        locations: list[tuple[str, str]],
        initialize_fn: Callable[[], dict[str, Any]],
        path_override: str | None = None,
        remove_if_empty: bool = False,
        remove_if_invalid: bool = False,
    ):
        """Initialize a SpiffyConfig instance.

        Args:
            model_class: The Pydantic model class for validation.
            locations: List of (relative_path, relative_to) tuples to search.
            initialize_fn: Function that returns default config data as dict.
            path_override: Optional absolute path override.
            remove_if_empty: If True, remove file when it becomes empty.
            remove_if_invalid: If True, remove and reinitialize invalid files.
        """
        self._model_class = model_class
        self._locations = locations
        self._initialize_fn = initialize_fn
        self._remove_if_empty = remove_if_empty
        self._remove_if_invalid = remove_if_invalid

        # Resolve the file path
        self._path = find_config_path(locations, path_override)

        # Load or initialize the data
        self._data = self._load_or_initialize()

    @property
    def data(self) -> TModel:
        """Get the underlying Pydantic model.

        Returns:
            The validated configuration model.
        """
        return self._data

    @property
    def path(self) -> Path:
        """Get the path to the configuration file.

        Returns:
            Path to the config file.
        """
        return self._path

    def update(self, mutator: Callable[[TModel], None]) -> None:
        """Update the configuration data and persist to disk atomically.

        The mutator function receives the current data model and can modify it.
        After the mutator runs, the data is written to disk atomically using
        a temp file + rename strategy.

        Args:
            mutator: Function that modifies the data model in place.
        """
        # Apply the mutation
        mutator(self._data)

        # Check if we should remove the file because it's empty
        if self._remove_if_empty and self._is_empty():
            if self._path.exists():
                self._path.unlink()
            return

        # Write atomically
        self._write_atomic()

    def delete(self) -> None:
        """Delete the configuration file if it exists."""
        if self._path.exists():
            self._path.unlink()

    def _load_or_initialize(self) -> TModel:
        """Load config from disk or initialize with defaults.

        Returns:
            Validated Pydantic model instance.

        Raises:
            ConfigValidationError: If validation fails and remove_if_invalid is False.
        """
        if not self._path.exists():
            # File doesn't exist, initialize with defaults
            return self._model_class(**self._initialize_fn())

        try:
            # Read and parse the JSON file
            with open(self._path) as f:
                data = json.load(f)

            # Validate with Pydantic
            return self._model_class(**data)

        except (json.JSONDecodeError, ValidationError) as e:
            # Handle malformed or invalid data
            if self._remove_if_invalid:
                # Remove the invalid file and reinitialize
                self._path.unlink()
                return self._model_class(**self._initialize_fn())
            else:
                raise ConfigValidationError(
                    f"Malformed data at {self._path}: {str(e)}"
                ) from e

    def _write_atomic(self) -> None:
        """Write the configuration to disk atomically.

        Uses a temp file + rename strategy to prevent corruption.
        Sets file permissions to 0o600 for security.
        """
        # Ensure parent directory exists
        self._path.parent.mkdir(parents=True, exist_ok=True)

        # Serialize to JSON with nice formatting (using aliases for camelCase)
        json_data = self._data.model_dump(
            mode="json", exclude_none=False, by_alias=True
        )
        json_str = json.dumps(json_data, indent=2) + "\n"

        # Write to a temporary file in the same directory
        fd, temp_path = tempfile.mkstemp(
            dir=self._path.parent, prefix=".tmp_", suffix=".json"
        )
        try:
            with os.fdopen(fd, "w") as f:
                f.write(json_str)

            # Set permissions to 0o600 (owner read/write only)
            os.chmod(temp_path, 0o600)

            # Atomically rename the temp file to the target path
            os.rename(temp_path, self._path)
        except Exception:
            # Clean up temp file on error
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            raise

    def _is_empty(self) -> bool:
        """Check if the configuration is empty (equivalent to default initialization).

        Returns:
            True if the config data is equivalent to an empty dict {}.
        """
        # Compare the serialized data to empty initialization
        current_data = self._data.model_dump(mode="json", exclude_none=True)
        empty_data = self._model_class(**{}).model_dump(mode="json", exclude_none=True)
        return current_data == empty_data

    @classmethod
    def load(
        cls,
        model_class: type[TModel],
        locations: list[tuple[str, str]],
        initialize_fn: Callable[[], dict[str, Any]],
        path_override: str | None = None,
        remove_if_empty: bool = False,
        remove_if_invalid: bool = False,
    ) -> "SpiffyConfig[TModel]":
        """Load a configuration, creating it with defaults if it doesn't exist.

        Args:
            model_class: The Pydantic model class for validation.
            locations: List of (relative_path, relative_to) tuples to search.
            initialize_fn: Function that returns default config data as dict.
            path_override: Optional absolute path override.
            remove_if_empty: If True, remove file when it becomes empty.
            remove_if_invalid: If True, remove and reinitialize invalid files.

        Returns:
            SpiffyConfig instance with loaded or initialized data.
        """
        return cls(
            model_class=model_class,
            locations=locations,
            initialize_fn=initialize_fn,
            path_override=path_override,
            remove_if_empty=remove_if_empty,
            remove_if_invalid=remove_if_invalid,
        )

    @classmethod
    def load_if_exists(
        cls,
        model_class: type[TModel],
        locations: list[tuple[str, str]],
        initialize_fn: Callable[[], dict[str, Any]],
        path_override: str | None = None,
        remove_if_empty: bool = False,
        remove_if_invalid: bool = False,
    ) -> Optional["SpiffyConfig[TModel]"]:
        """Load a configuration only if the file exists.

        Args:
            model_class: The Pydantic model class for validation.
            locations: List of (relative_path, relative_to) tuples to search.
            initialize_fn: Function that returns default config data as dict.
            path_override: Optional absolute path override.
            remove_if_empty: If True, remove file when it becomes empty.
            remove_if_invalid: If True, remove and reinitialize invalid files.

        Returns:
            SpiffyConfig instance if file exists, None otherwise.
        """
        # Check if any of the paths exist
        path = find_config_path(locations, path_override)
        if not path.exists():
            return None

        return cls(
            model_class=model_class,
            locations=locations,
            initialize_fn=initialize_fn,
            path_override=path_override,
            remove_if_empty=remove_if_empty,
            remove_if_invalid=remove_if_invalid,
        )
