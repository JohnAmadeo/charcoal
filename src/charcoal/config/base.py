"""Base configuration class implementing the Spiffy pattern."""

import json
import os
import tempfile
from pathlib import Path
from typing import Any, ClassVar, Generic, TypeVar

from pydantic import BaseModel, ValidationError

# Type variable for the pydantic model
T = TypeVar("T", bound=BaseModel)


class ConfigError(Exception):
    """Exception raised when configuration operations fail."""

    pass


class SpiffyConfig(Generic[T]):
    """Base class for configuration persistence using the Spiffy pattern.

    This class provides:
    - JSON file persistence with atomic writes
    - Validation via pydantic models
    - Default value initialization
    - File permission management (0o600)
    - Optional removal when empty or invalid

    Subclasses should define:
    - model_class: The pydantic model class for validation
    - file_path: The path to the configuration file
    - remove_if_empty: Whether to remove the file when data is empty
    - remove_if_invalid: Whether to remove the file on validation errors

    Example:
        class MyConfig(SpiffyConfig[MyModel]):
            model_class = MyModel
            file_path = Path.home() / ".my_config"
            remove_if_empty = False
            remove_if_invalid = False

            @classmethod
            def get_default_data(cls) -> MyModel:
                return MyModel(field="default")
    """

    # Subclasses must define these
    model_class: ClassVar[type[BaseModel]]
    file_path: ClassVar[Path]
    remove_if_empty: ClassVar[bool] = False
    remove_if_invalid: ClassVar[bool] = False

    def __init__(self, data: T):
        """Initialize the config with validated data.

        Args:
            data: The pydantic model instance containing the config data.
        """
        self._data = data

    @classmethod
    def get_default_data(cls) -> T:
        """Get the default configuration data.

        Subclasses should override this to provide custom defaults.

        Returns:
            A new instance of the model with default values.
        """
        return cls.model_class()  # type: ignore

    @classmethod
    def load(cls) -> "SpiffyConfig[T]":
        """Load configuration from disk or create with defaults.

        If the file doesn't exist, creates a new config with default values
        and persists it to disk.

        Returns:
            A SpiffyConfig instance with loaded or default data.

        Raises:
            ConfigError: If the file exists but cannot be read or parsed.
        """
        if cls.file_path.exists():
            return cls._load_existing()
        else:
            # Create new config with defaults
            instance = cls(cls.get_default_data())
            instance.save()
            return instance

    @classmethod
    def load_if_exists(cls) -> "SpiffyConfig[T] | None":
        """Load configuration from disk if it exists.

        Returns:
            A SpiffyConfig instance if the file exists, None otherwise.

        Raises:
            ConfigError: If the file exists but cannot be read or parsed.
        """
        if cls.file_path.exists():
            return cls._load_existing()
        return None

    @classmethod
    def _load_existing(cls) -> "SpiffyConfig[T]":
        """Load an existing configuration file.

        Returns:
            A SpiffyConfig instance with loaded data.

        Raises:
            ConfigError: If the file cannot be read or parsed.
        """
        try:
            with open(cls.file_path) as f:
                raw_data = json.load(f)

            # Validate with pydantic
            try:
                data = cls.model_class(**raw_data)  # type: ignore
            except ValidationError as e:
                if cls.remove_if_invalid:
                    # Remove invalid file and return defaults
                    cls.file_path.unlink()
                    return cls(cls.get_default_data())
                else:
                    raise ConfigError(f"Invalid configuration in {cls.file_path}: {e}") from e

            return cls(data)

        except json.JSONDecodeError as e:
            if cls.remove_if_invalid:
                # Remove invalid file and return defaults
                cls.file_path.unlink()
                return cls(cls.get_default_data())
            else:
                raise ConfigError(f"Invalid JSON in {cls.file_path}: {e}") from e

        except OSError as e:
            raise ConfigError(f"Failed to read {cls.file_path}: {e}") from e

    @property
    def data(self) -> T:
        """Get the underlying pydantic model.

        Returns:
            The pydantic model instance.
        """
        return self._data

    def update(self, **kwargs: Any) -> None:
        """Update configuration fields and persist to disk.

        Args:
            **kwargs: Field names and new values to update.

        Raises:
            ValidationError: If the updated data fails validation.
            ConfigError: If the file cannot be written.
        """
        # Create a new model instance with updated fields
        updated_dict = self._data.model_dump()
        updated_dict.update(kwargs)
        self._data = self.model_class(**updated_dict)  # type: ignore

        # Persist to disk
        self.save()

    def save(self) -> None:
        """Save configuration to disk atomically.

        Uses atomic write (write to temp file, then rename) to prevent corruption.
        Sets file permissions to 0o600 (owner read/write only).

        If remove_if_empty is True and the data is empty (all fields are default/None),
        removes the file instead of saving.

        Raises:
            ConfigError: If the file cannot be written.
        """
        # Check if we should remove empty configs
        if self.remove_if_empty and self._is_empty():
            self.delete()
            return

        # Ensure parent directory exists
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

        # Serialize to JSON with 2-space indentation
        json_data = self._data.model_dump_json(indent=2, exclude_none=False)

        try:
            # Atomic write: write to temp file then rename
            fd, temp_path = tempfile.mkstemp(
                dir=self.file_path.parent, prefix=f".{self.file_path.name}.", suffix=".tmp"
            )

            try:
                # Write data to temp file
                os.write(fd, json_data.encode("utf-8"))
                os.close(fd)

                # Set restrictive permissions (owner read/write only)
                os.chmod(temp_path, 0o600)

                # Atomic rename
                os.rename(temp_path, self.file_path)

            except Exception:
                # Clean up temp file on error
                try:
                    os.close(fd)
                except OSError:
                    pass
                try:
                    os.unlink(temp_path)
                except OSError:
                    pass
                raise

        except OSError as e:
            raise ConfigError(f"Failed to write {self.file_path}: {e}") from e

    def delete(self) -> None:
        """Remove the configuration file from disk.

        Does nothing if the file doesn't exist.
        """
        try:
            self.file_path.unlink(missing_ok=True)
        except OSError as e:
            raise ConfigError(f"Failed to delete {self.file_path}: {e}") from e

    def _is_empty(self) -> bool:
        """Check if the configuration is empty.

        A config is considered empty if all fields are None, empty strings,
        empty lists, empty dicts, False, or 0.

        Returns:
            True if the config is empty, False otherwise.
        """
        data_dict = self._data.model_dump()

        def is_empty_value(value):
            """Check if a single value is considered empty."""
            if value is None:
                return True
            if value == "" or value == [] or value == {}:
                return True
            if value is False or value == 0:
                return True
            if isinstance(value, dict):
                return all(is_empty_value(v) for v in value.values())
            return False

        return all(is_empty_value(value) for value in data_dict.values())
