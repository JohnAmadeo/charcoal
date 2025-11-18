"""Base configuration persistence system using Pydantic models."""

import json
import os
import tempfile
from pathlib import Path
from typing import Callable, Generic, Optional, Type, TypeVar

from pydantic import BaseModel, ValidationError

from ..utils.paths import resolve_config_path

# Type variable for the Pydantic model
TModel = TypeVar("TModel", bound=BaseModel)


class ConfigValidationError(Exception):
    """Raised when configuration file contains invalid data."""
    pass


class DefaultLocation:
    """Defines a default location for a configuration file."""

    def __init__(self, relative_path: str, relative_to: str):
        """
        Create a default location specification.

        Args:
            relative_path: Path relative to the base directory
            relative_to: Either 'USER_HOME' or 'REPO'
        """
        self.relative_path = relative_path
        self.relative_to = relative_to


class SpiffyConfig(Generic[TModel]):
    """
    Base class for configuration persistence using Pydantic models.

    This class implements the "Spiffy" pattern for Schematized Persisted Files.
    It handles JSON persistence, validation, atomic writes, and default value handling.

    Type parameters:
        TModel: The Pydantic model class for the configuration data
    """

    def __init__(
        self,
        model_class: Type[TModel],
        default_locations: list[DefaultLocation],
        remove_if_empty: bool = False,
        remove_if_invalid: bool = False,
    ):
        """
        Initialize the configuration manager.

        Args:
            model_class: The Pydantic model class for validation
            default_locations: List of default file locations to check
            remove_if_empty: If True, delete the file when data equals {}
            remove_if_invalid: If True, delete invalid config and reinitialize
        """
        self._model_class = model_class
        self._default_locations = default_locations
        self._remove_if_empty = remove_if_empty
        self._remove_if_invalid = remove_if_invalid
        self._data: Optional[TModel] = None
        self._path: Optional[Path] = None

    def _determine_path(self, path_override: Optional[str] = None) -> Path:
        """
        Determine the config file path to use.

        Checks locations in order and returns the first existing file,
        or the first location if none exist.

        Args:
            path_override: Optional absolute path override

        Returns:
            Path to use for the config file
        """
        if path_override:
            return Path(path_override)

        # Build list of paths to check
        paths = []
        for location in self._default_locations:
            try:
                path = resolve_config_path(
                    location.relative_path,
                    location.relative_to,
                    path_override
                )
                paths.append(path)
            except Exception:
                # If we can't resolve a path (e.g., not in a repo), skip it
                continue

        if not paths:
            raise ValueError("No valid default locations could be resolved")

        # Return first existing path, or first path if none exist
        for path in paths:
            if path.exists():
                return path
        return paths[0]

    def _read_or_init(self, file_path: Path) -> TModel:
        """
        Read config from disk or initialize with defaults.

        Args:
            file_path: Path to the config file

        Returns:
            Validated configuration data

        Raises:
            ConfigValidationError: If data is invalid and remove_if_invalid is False
        """
        try:
            if file_path.exists():
                # Read and parse JSON
                with open(file_path, "r") as f:
                    data = json.load(f)

                # Validate against schema
                try:
                    return self._model_class.model_validate(data)
                except ValidationError as e:
                    raise ConfigValidationError(
                        f"Malformed data at {file_path}: {e}"
                    ) from e
            else:
                # Initialize with empty dict (Pydantic will use defaults)
                return self._model_class.model_validate({})

        except (json.JSONDecodeError, ConfigValidationError) as e:
            if self._remove_if_invalid:
                # Remove invalid file and reinitialize
                if file_path.exists():
                    file_path.unlink()
                return self._model_class.model_validate({})
            else:
                if isinstance(e, ConfigValidationError):
                    raise
                raise ConfigValidationError(f"Malformed data at {file_path}") from e

    def load(self, path_override: Optional[str] = None) -> "SpiffyConfig[TModel]":
        """
        Load the configuration from disk.

        Args:
            path_override: Optional absolute path override

        Returns:
            self for method chaining
        """
        self._path = self._determine_path(path_override)
        self._data = self._read_or_init(self._path)
        return self

    def load_if_exists(
        self, path_override: Optional[str] = None
    ) -> Optional["SpiffyConfig[TModel]"]:
        """
        Load the configuration only if the file exists.

        Args:
            path_override: Optional absolute path override

        Returns:
            self if file exists, None otherwise
        """
        path = self._determine_path(path_override)
        if not path.exists():
            return None

        self._path = path
        self._data = self._read_or_init(self._path)
        return self

    @property
    def data(self) -> TModel:
        """
        Get the configuration data.

        Returns:
            The Pydantic model instance

        Raises:
            RuntimeError: If load() hasn't been called yet
        """
        if self._data is None:
            raise RuntimeError("Configuration not loaded. Call load() first.")
        return self._data

    @property
    def path(self) -> Path:
        """
        Get the configuration file path.

        Returns:
            Path to the config file

        Raises:
            RuntimeError: If load() hasn't been called yet
        """
        if self._path is None:
            raise RuntimeError("Configuration not loaded. Call load() first.")
        return self._path

    def update(self, mutator: Callable[[TModel], None]) -> None:
        """
        Update the configuration and persist to disk atomically.

        The mutator function receives the current data and can modify it in place.
        After mutation, the data is validated and written atomically.

        Args:
            mutator: Function that modifies the configuration data

        Raises:
            RuntimeError: If load() hasn't been called yet
        """
        if self._data is None or self._path is None:
            raise RuntimeError("Configuration not loaded. Call load() first.")

        # Apply the mutation
        mutator(self._data)

        # Check if we should remove the file because it's empty
        # Exclude None values and unset fields to match TypeScript behavior
        data_dict = self._data.model_dump(exclude_none=True, exclude_unset=True)
        if self._remove_if_empty and data_dict == {}:
            if self._path.exists():
                self._path.unlink()
            return

        # Write atomically: write to temp file, then rename
        self._write_atomic(self._path, self._data)

    def delete(self, path_override: Optional[str] = None) -> None:
        """
        Delete the configuration file.

        Args:
            path_override: Optional absolute path override
        """
        path = self._determine_path(path_override)
        if path.exists():
            path.unlink()

    def _write_atomic(self, file_path: Path, data: TModel) -> None:
        """
        Write configuration to disk atomically.

        Uses a temporary file + rename to ensure atomicity.

        Args:
            file_path: Target file path
            data: Configuration data to write
        """
        # Ensure parent directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # Serialize to JSON with nice formatting
        json_str = json.dumps(
            data.model_dump(exclude_none=False, mode="json"),
            indent=2,
            ensure_ascii=False
        )

        # Write to temp file in same directory (for atomic rename)
        fd, temp_path = tempfile.mkstemp(
            dir=file_path.parent,
            prefix=f".{file_path.name}.",
            suffix=".tmp"
        )

        try:
            # Write data with 0o600 permissions
            with os.fdopen(fd, "w") as f:
                f.write(json_str)

            # Set permissions (important for sensitive configs)
            os.chmod(temp_path, 0o600)

            # Atomic rename
            os.rename(temp_path, file_path)
        except Exception:
            # Clean up temp file on error
            try:
                os.unlink(temp_path)
            except Exception:
                pass
            raise
