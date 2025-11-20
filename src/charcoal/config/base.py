"""Base configuration class implementing the Spiffy pattern."""

import json
import os
import tempfile
from pathlib import Path
from typing import Any, Callable, Generic, Optional, TypeVar

from pydantic import BaseModel, ValidationError

from ..utils.paths import resolve_config_path

# Type variable for the pydantic model
TData = TypeVar("TData", bound=BaseModel)


class ConfigValidationError(Exception):
    """Raised when configuration validation fails."""

    pass


class SpiffyConfig(Generic[TData]):
    """
    Base class for Spiffy (Schematized Persisted Files) configuration.

    This implements the pattern from TypeScript's spiffy.ts, providing:
    - JSON persistence with atomic writes
    - Schema validation via pydantic
    - Default value initialization
    - File permission management (0o600)
    - Optional removal when empty

    The class is generic over TData, which must be a pydantic BaseModel.
    """

    def __init__(
        self,
        data: TData,
        file_path: Path,
        remove_if_empty: bool = False,
        model_class: type[TData] = None,
    ):
        """
        Initialize a SpiffyConfig instance.

        Args:
            data: The validated pydantic model instance
            file_path: The path to the config file
            remove_if_empty: Whether to remove the file when it becomes empty
            model_class: The pydantic model class (needed for validation)
        """
        self._data = data
        self._file_path = file_path
        self._remove_if_empty = remove_if_empty
        self._model_class = model_class

    @property
    def data(self) -> TData:
        """Get the underlying data model."""
        return self._data

    @property
    def path(self) -> Path:
        """Get the config file path."""
        return self._file_path

    def update(self, mutator: Callable[[TData], None]) -> None:
        """
        Update the config by mutating the data and atomically writing to disk.

        Args:
            mutator: A function that mutates the data model in place
        """
        # Apply the mutation
        mutator(self._data)

        # Check if we should remove the file because it's empty
        should_remove = self._remove_if_empty and self._is_empty()

        if should_remove:
            # Remove the file if it exists
            if self._file_path.exists():
                self._file_path.unlink()
        else:
            # Atomically write the updated data to disk
            self._atomic_write()

    def delete(self) -> None:
        """Delete the configuration file if it exists."""
        if self._file_path.exists():
            self._file_path.unlink()

    def _is_empty(self) -> bool:
        """
        Check if the config data is effectively empty (only has default values).

        This matches the TypeScript behavior:
        cuteString(_data) === cuteString({})
        """
        # Get the JSON representation, excluding unset and None values
        data_dict = self._data.model_dump(
            mode="json", exclude_unset=True, exclude_none=True
        )
        # Consider it empty if it's an empty dict
        return data_dict == {}

    def _atomic_write(self) -> None:
        """
        Atomically write the config data to disk.

        Uses a temp file + rename to ensure atomic writes and prevent corruption.
        Sets file permissions to 0o600 (owner read/write only).
        """
        # Ensure the parent directory exists
        self._file_path.parent.mkdir(parents=True, exist_ok=True)

        # Serialize to JSON with pretty formatting (matching cuteString)
        # Use by_alias=True to ensure field aliases are used in the output
        json_data = self._data.model_dump_json(
            indent=2, exclude_unset=True, exclude_none=True, by_alias=True
        )

        # Write to a temporary file in the same directory
        fd, temp_path = tempfile.mkstemp(
            dir=self._file_path.parent,
            prefix=f".{self._file_path.name}.",
            suffix=".tmp",
        )

        try:
            # Write the data with proper permissions
            with os.fdopen(fd, "w") as f:
                f.write(json_data)

            # Set file permissions to 0o600 (owner read/write only)
            os.chmod(temp_path, 0o600)

            # Atomically rename the temp file to the target file
            os.replace(temp_path, self._file_path)
        except Exception:
            # Clean up the temp file if something went wrong
            try:
                os.unlink(temp_path)
            except OSError:
                pass
            raise

    @classmethod
    def _read_or_init(
        cls,
        file_path: Path,
        model_class: type[TData],
        initialize: Callable[[], dict[str, Any]],
        remove_if_invalid: bool,
    ) -> TData:
        """
        Read and validate config from disk, or initialize with defaults.

        Args:
            file_path: Path to the config file
            model_class: The pydantic model class
            initialize: Function that returns default values
            remove_if_invalid: Whether to remove invalid config files

        Returns:
            The validated data model

        Raises:
            ConfigValidationError: If validation fails and remove_if_invalid is False
        """
        try:
            if file_path.exists():
                # Read and parse the file
                with open(file_path, "r") as f:
                    json_data = json.load(f)

                # Validate against the schema
                data = model_class.model_validate(json_data)
                return data
            else:
                # File doesn't exist, initialize with defaults
                default_data = initialize()
                return model_class.model_validate(default_data)

        except (json.JSONDecodeError, ValidationError) as e:
            # Validation or parsing failed
            if remove_if_invalid:
                # Remove the invalid file and return defaults
                if file_path.exists():
                    file_path.unlink()
                default_data = initialize()
                return model_class.model_validate(default_data)
            else:
                # Raise an error
                raise ConfigValidationError(f"Malformed data at {file_path}") from e

    @classmethod
    def load(
        cls,
        model_class: type[TData],
        default_locations: list[tuple[str, str]],
        initialize: Callable[[], dict[str, Any]],
        path_override: Optional[str] = None,
        remove_if_empty: bool = False,
        remove_if_invalid: bool = False,
    ) -> "SpiffyConfig[TData]":
        """
        Load a config from disk or initialize with defaults.

        Args:
            model_class: The pydantic model class
            default_locations: List of (relative_path, relative_to) tuples
            initialize: Function that returns default values
            path_override: Optional absolute path override
            remove_if_empty: Whether to remove the file when it becomes empty
            remove_if_invalid: Whether to remove invalid config files

        Returns:
            A SpiffyConfig instance
        """
        # Determine the file path
        file_path = cls._determine_path(default_locations, path_override)

        # Read or initialize the data
        data = cls._read_or_init(
            file_path, model_class, initialize, remove_if_invalid
        )

        # Create and return the config instance
        return cls(
            data=data,
            file_path=file_path,
            remove_if_empty=remove_if_empty,
            model_class=model_class,
        )

    @classmethod
    def load_if_exists(
        cls,
        model_class: type[TData],
        default_locations: list[tuple[str, str]],
        initialize: Callable[[], dict[str, Any]],
        path_override: Optional[str] = None,
        remove_if_empty: bool = False,
        remove_if_invalid: bool = False,
    ) -> Optional["SpiffyConfig[TData]"]:
        """
        Load a config from disk only if it exists, otherwise return None.

        Args:
            model_class: The pydantic model class
            default_locations: List of (relative_path, relative_to) tuples
            initialize: Function that returns default values
            path_override: Optional absolute path override
            remove_if_empty: Whether to remove the file when it becomes empty
            remove_if_invalid: Whether to remove invalid config files

        Returns:
            A SpiffyConfig instance if the file exists, None otherwise
        """
        # Determine the file path
        file_path = cls._determine_path(default_locations, path_override)

        # Check if the file exists
        if not file_path.exists():
            return None

        # Load the config
        return cls.load(
            model_class=model_class,
            default_locations=default_locations,
            initialize=initialize,
            path_override=path_override,
            remove_if_empty=remove_if_empty,
            remove_if_invalid=remove_if_invalid,
        )

    @classmethod
    def _determine_path(
        cls,
        default_locations: list[tuple[str, str]],
        path_override: Optional[str] = None,
    ) -> Path:
        """
        Determine the config file path, checking multiple locations.

        Args:
            default_locations: List of (relative_path, relative_to) tuples
            path_override: Optional absolute path override

        Returns:
            The resolved file path (may not exist yet)
        """
        if path_override:
            return Path(path_override).resolve()

        # Try each default location in order
        for relative_path, relative_to in default_locations:
            try:
                path = resolve_config_path(relative_path, relative_to)
                if path.exists():
                    return path
            except Exception:
                # If we can't resolve a path (e.g., no repo for REPO paths),
                # continue to the next location
                continue

        # If no existing file found, use the first location
        relative_path, relative_to = default_locations[0]
        return resolve_config_path(relative_path, relative_to)
