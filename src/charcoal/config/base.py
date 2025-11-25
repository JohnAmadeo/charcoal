"""Base configuration class for Charcoal using Pydantic."""

import json
import os
import tempfile
from abc import ABC
from pathlib import Path
from typing import Any, Callable, Generic, Optional, TypeVar

from pydantic import BaseModel, ValidationError

from charcoal.utils.paths import resolve_path

T = TypeVar("T", bound=BaseModel)
H = TypeVar("H")


class SpiffyConfig(ABC, Generic[T, H]):
    """
    Base class for schematized, persisted file (Spiffy) configuration management.

    Handles JSON persistence, validation, atomic writes, and default value handling
    using Pydantic models.
    """

    def __init__(
        self,
        data: T,
        file_path: str,
        update_fn: Callable[[Callable[[T], None]], None],
        helper_fns: H,
    ):
        """
        Initialize a SpiffyConfig instance.

        Args:
            data: The loaded/initialized pydantic model data
            file_path: Path to the configuration file
            update_fn: Function to call when data is updated
            helper_fns: Helper functions specific to this config type
        """
        self._data = data
        self._file_path = file_path
        self._update_fn = update_fn
        self._helper_fns = helper_fns

    @property
    def data(self) -> T:
        """Access the underlying pydantic model."""
        return self._data

    @property
    def path(self) -> str:
        """Get the file path for this config."""
        return self._file_path

    def update(self, mutator: Callable[[T], None]) -> None:
        """
        Update the configuration data and persist to disk.

        Args:
            mutator: Function that modifies the data object
        """
        self._update_fn(mutator)

    def delete(self) -> None:
        """Delete the configuration file if it exists."""
        if os.path.exists(self._file_path):
            os.remove(self._file_path)

    def __getattr__(self, name: str) -> Any:
        """Delegate attribute access to helper functions."""
        if name.startswith("_"):
            raise AttributeError(f"No attribute '{name}'")
        if hasattr(self._helper_fns, name):
            return getattr(self._helper_fns, name)
        raise AttributeError(f"'{type(self).__name__}' has no attribute '{name}'")


class ConfigFactory(Generic[T, H]):
    """Factory for creating SpiffyConfig instances."""

    def __init__(
        self,
        model_class: type[T],
        default_locations: list[tuple[str, str]],
        initialize: Callable[[], dict[str, Any]],
        helper_functions: Callable[[T], H],
        remove_if_empty: bool = False,
        remove_if_invalid: bool = False,
    ):
        """
        Initialize a ConfigFactory.

        Args:
            model_class: The Pydantic model class for data validation
            default_locations: List of (relative_path, relative_to) tuples for config paths
            initialize: Function to create default data
            helper_functions: Function to create helper functions for the config
            remove_if_empty: Whether to delete config if it becomes empty
            remove_if_invalid: Whether to delete and reinitialize if config is invalid
        """
        self.model_class = model_class
        self.default_locations = default_locations
        self.initialize = initialize
        self.helper_functions = helper_functions
        self.remove_if_empty = remove_if_empty
        self.remove_if_invalid = remove_if_invalid

    def _determine_path(self, override_path: Optional[str] = None) -> str:
        """Determine which config file path to use."""
        if override_path:
            return override_path

        # Check each default location in order
        for relative_path, relative_to in self.default_locations:
            try:
                path = resolve_path(relative_path, relative_to)
                if os.path.exists(path):
                    return path
            except Exception:
                # If we can't resolve this location, try the next one
                continue

        # Return the first location as default (will be created if needed)
        relative_path, relative_to = self.default_locations[0]
        return resolve_path(relative_path, relative_to)

    def _read_or_init(self, file_path: str) -> T:
        """Read config from file or initialize with defaults."""
        try:
            if os.path.exists(file_path):
                with open(file_path, "r") as f:
                    data = json.load(f)
            else:
                data = self.initialize()

            # Validate using the pydantic model
            return self.model_class(**data)
        except (json.JSONDecodeError, ValidationError) as e:
            if self.remove_if_invalid:
                if os.path.exists(file_path):
                    os.remove(file_path)
                return self.model_class(**self.initialize())
            else:
                raise ValueError(f"Malformed data at {file_path}: {e}")

    def _write_atomic(self, file_path: str, data: T) -> None:
        """Write data to file atomically (temp file + rename)."""
        # Ensure parent directory exists
        os.makedirs(os.path.dirname(file_path), exist_ok=True)

        # Write to temp file first
        temp_fd, temp_path = tempfile.mkstemp(
            dir=os.path.dirname(file_path),
            prefix=".tmp_",
        )
        try:
            with os.fdopen(temp_fd, "w") as f:
                json.dump(data.model_dump(), f, indent=2)
                f.write("\n")
            # Set permissions on temp file
            os.chmod(temp_path, 0o600)
            # Atomic rename
            os.replace(temp_path, file_path)
        except Exception:
            # Clean up temp file if something went wrong
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise

    def _cute_string(self, obj: Any) -> str:
        """Convert object to formatted JSON string."""
        return json.dumps(obj, indent=2)

    def load(self, override_path: Optional[str] = None) -> SpiffyConfig[T, H]:
        """
        Load configuration, creating if it doesn't exist.

        Args:
            override_path: Optional path override

        Returns:
            SpiffyConfig instance
        """
        file_path = self._determine_path(override_path)
        data = self._read_or_init(file_path)

        # Create update function first so helpers can access it
        def update_fn(mutator: Callable[[T], None]) -> None:
            mutator(data)
            # Check if should be removed because empty
            if self.remove_if_empty:
                if self._cute_string(data.model_dump()) == self._cute_string({}):
                    if os.path.exists(file_path):
                        os.remove(file_path)
                    return
            # Otherwise write to disk
            self._write_atomic(file_path, data)

        def delete_fn() -> None:
            if os.path.exists(file_path):
                os.remove(file_path)

        # Create helpers, passing data and update function
        helper_fns = self.helper_functions(data)

        config = SpiffyConfig(data, file_path, update_fn, helper_fns)
        # Attach delete method
        config.delete = delete_fn

        # Store update_fn on config for helpers that need it
        config._update_fn_ref = update_fn

        return config

    def load_if_exists(self, override_path: Optional[str] = None) -> Optional[SpiffyConfig[T, H]]:
        """
        Load configuration if it exists, return None otherwise.

        Args:
            override_path: Optional path override

        Returns:
            SpiffyConfig instance or None
        """
        file_path = self._determine_path(override_path)
        if not os.path.exists(file_path):
            return None
        return self.load(override_path)

    def delete(self) -> None:
        """Delete all default config files."""
        for relative_path, relative_to in self.default_locations:
            try:
                path = resolve_path(relative_path, relative_to)
                if os.path.exists(path):
                    os.remove(path)
            except Exception:
                pass
