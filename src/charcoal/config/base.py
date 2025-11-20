"""Base configuration class implementing the Spiffy pattern."""

import json
import os
import tempfile
from pathlib import Path
from typing import Callable, Generic, Optional, TypeVar

from pydantic import BaseModel, ValidationError

from charcoal.utils.paths import PreconditionsFailedError, find_existing_config

# Type variable for the pydantic model
TModel = TypeVar("TModel", bound=BaseModel)


class ConfigError(Exception):
    """Base exception for configuration errors."""

    pass


class SpiffyConfig(Generic[TModel]):
    """Base class for Spiffy-pattern configuration management.

    This class provides:
    - Atomic file writes (write to temp file, then rename)
    - File permissions (0o600 for sensitive configs)
    - Default value initialization
    - Validation via pydantic models
    - Optional removal when empty or invalid

    Type Parameters:
        TModel: The pydantic model class for the configuration data.
    """

    def __init__(
        self,
        model_class: type[TModel],
        locations: list[tuple[str, str]],
        default_factory: Callable[[], dict],
        override_path: Optional[str] = None,
        remove_if_empty: bool = False,
        remove_if_invalid: bool = False,
    ):
        """Initialize a SpiffyConfig instance.

        Args:
            model_class: The pydantic model class to use for validation.
            locations: List of (relative_path, relative_to) tuples for config file locations.
            default_factory: Callable that returns default data as a dict.
            override_path: Optional override path (e.g., from environment variable).
            remove_if_empty: If True, delete the config file when it becomes empty.
            remove_if_invalid: If True, delete and reinitialize invalid config files.
        """
        self._model_class = model_class
        self._locations = locations
        self._default_factory = default_factory
        self._override_path = override_path
        self._remove_if_empty = remove_if_empty
        self._remove_if_invalid = remove_if_invalid

        # Determine the config file path
        try:
            self._path = find_existing_config(locations, override_path)
        except PreconditionsFailedError:
            # If we can't find the path (e.g., not in a git repo), we'll fail on load
            self._path = None

        # Load the configuration data
        self._data = self._load_data()

    @property
    def data(self) -> TModel:
        """Get the current configuration data (immutable)."""
        return self._data

    @property
    def path(self) -> Path:
        """Get the path to the configuration file."""
        if self._path is None:
            raise PreconditionsFailedError(
                "Cannot determine config path. Are you in a git repository?"
            )
        return self._path

    def _load_data(self) -> TModel:
        """Load configuration data from file or initialize with defaults.

        Returns:
            Validated configuration data.

        Raises:
            ConfigError: If file has invalid data and remove_if_invalid is False.
            PreconditionsFailedError: If path cannot be determined.
        """
        if self._path is None:
            raise PreconditionsFailedError(
                "Cannot determine config path. Are you in a git repository?"
            )

        if self._path.exists():
            try:
                with open(self._path, "r", encoding="utf-8") as f:
                    raw_data = json.load(f)
                return self._model_class.model_validate(raw_data)
            except (json.JSONDecodeError, ValidationError) as e:
                if self._remove_if_invalid:
                    # Delete invalid file and return defaults
                    self._path.unlink(missing_ok=True)
                    return self._model_class.model_validate(self._default_factory())
                else:
                    raise ConfigError(
                        f"Malformed configuration data at {self._path}: {e}"
                    ) from e
        else:
            # File doesn't exist, return defaults
            return self._model_class.model_validate(self._default_factory())

    def update(self, mutator: Callable[[TModel], None]) -> None:
        """Update the configuration data and persist to disk.

        The mutator function receives the current data model and can modify it in place.
        After mutation, the data is validated and written atomically to disk.

        Args:
            mutator: Function that modifies the data model.

        Raises:
            ValidationError: If the mutated data fails validation.
            PreconditionsFailedError: If path cannot be determined.
        """
        if self._path is None:
            raise PreconditionsFailedError(
                "Cannot determine config path. Are you in a git repository?"
            )

        # Apply the mutation
        mutator(self._data)

        # Re-validate after mutation
        self._data = self._model_class.model_validate(self._data.model_dump())

        # Check if we should remove the file because it's empty
        if self._remove_if_empty and self._is_empty(self._data):
            self._path.unlink(missing_ok=True)
        else:
            self._write_atomic(self._data)

    def delete(self) -> None:
        """Delete the configuration file.

        Raises:
            PreconditionsFailedError: If path cannot be determined.
        """
        if self._path is None:
            raise PreconditionsFailedError(
                "Cannot determine config path. Are you in a git repository?"
            )
        self._path.unlink(missing_ok=True)

    def _is_empty(self, data: TModel) -> bool:
        """Check if the configuration data is effectively empty.

        Args:
            data: The configuration data to check.

        Returns:
            True if the data is equivalent to an empty dict or default values.
        """
        # Compare serialized forms (excluding defaults)
        data_dict = data.model_dump(exclude_defaults=True, exclude_none=True)
        return len(data_dict) == 0

    def _write_atomic(self, data: TModel) -> None:
        """Write configuration data atomically with proper permissions.

        Uses a temporary file + rename pattern to ensure atomic writes.

        Args:
            data: The configuration data to write.

        Raises:
            PreconditionsFailedError: If path cannot be determined.
        """
        if self._path is None:
            raise PreconditionsFailedError(
                "Cannot determine config path. Are you in a git repository?"
            )

        # Ensure parent directory exists
        self._path.parent.mkdir(parents=True, exist_ok=True)

        # Write to temporary file in the same directory
        fd, temp_path = tempfile.mkstemp(
            dir=self._path.parent,
            prefix=f".{self._path.name}.",
            suffix=".tmp",
        )

        try:
            # Convert to JSON with 2-space indentation (matching cuteString)
            # Use by_alias to serialize with camelCase field names
            json_data = json.dumps(
                data.model_dump(exclude_none=False, mode="json", by_alias=True),
                indent=2,
                ensure_ascii=False,
            )

            # Write to temp file with restricted permissions
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(json_data)

            # Set permissions to 0o600 (owner read/write only)
            os.chmod(temp_path, 0o600)

            # Atomic rename
            os.rename(temp_path, self._path)
        except Exception:
            # Clean up temp file on error
            try:
                os.unlink(temp_path)
            except OSError:
                pass
            raise

    @classmethod
    def load(
        cls,
        model_class: type[TModel],
        locations: list[tuple[str, str]],
        default_factory: Callable[[], dict],
        override_path: Optional[str] = None,
        remove_if_empty: bool = False,
        remove_if_invalid: bool = False,
    ) -> "SpiffyConfig[TModel]":
        """Load a configuration, creating it with defaults if it doesn't exist.

        Args:
            model_class: The pydantic model class to use for validation.
            locations: List of (relative_path, relative_to) tuples for config file locations.
            default_factory: Callable that returns default data as a dict.
            override_path: Optional override path (e.g., from environment variable).
            remove_if_empty: If True, delete the config file when it becomes empty.
            remove_if_invalid: If True, delete and reinitialize invalid config files.

        Returns:
            A SpiffyConfig instance with loaded or default data.

        Raises:
            ConfigError: If file has invalid data and remove_if_invalid is False.
            PreconditionsFailedError: If not in a git repo.
        """
        return cls(
            model_class=model_class,
            locations=locations,
            default_factory=default_factory,
            override_path=override_path,
            remove_if_empty=remove_if_empty,
            remove_if_invalid=remove_if_invalid,
        )

    @classmethod
    def load_if_exists(
        cls,
        model_class: type[TModel],
        locations: list[tuple[str, str]],
        default_factory: Callable[[], dict],
        override_path: Optional[str] = None,
        remove_if_empty: bool = False,
        remove_if_invalid: bool = False,
    ) -> Optional["SpiffyConfig[TModel]"]:
        """Load a configuration only if it exists, otherwise return None.

        Args:
            model_class: The pydantic model class to use for validation.
            locations: List of (relative_path, relative_to) tuples for config file locations.
            default_factory: Callable that returns default data as a dict.
            override_path: Optional override path (e.g., from environment variable).
            remove_if_empty: If True, delete the config file when it becomes empty.
            remove_if_invalid: If True, delete and reinitialize invalid config files.

        Returns:
            A SpiffyConfig instance if the file exists, None otherwise.

        Raises:
            ConfigError: If file has invalid data and remove_if_invalid is False.
            PreconditionsFailedError: If not in a git repo.
        """
        try:
            path = find_existing_config(locations, override_path)
            if not path.exists():
                return None
            return cls.load(
                model_class=model_class,
                locations=locations,
                default_factory=default_factory,
                override_path=override_path,
                remove_if_empty=remove_if_empty,
                remove_if_invalid=remove_if_invalid,
            )
        except PreconditionsFailedError:
            return None
