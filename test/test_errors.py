"""Tests for custom exception classes."""

import pytest

from charcoal.errors import (
    BadTrunkOperationError,
    BlockedDuringRebaseError,
    CharcoalError,
    CommandFailedError,
    CommandKilledError,
    ConcurrentExecutionError,
    DetachedError,
    ExitFailedError,
    KilledError,
    NoBranchError,
    NoGraphiteContinueError,
    NonInteractiveError,
    PreconditionsFailedError,
    RebaseConflictError,
    UntrackedBranchError,
)


class TestCharcoalError:
    """Tests for the base CharcoalError class."""

    def test_default_exit_code(self):
        """Test that default exit code is 1."""
        error = CharcoalError("test message")
        assert error.exit_code == 1
        assert str(error) == "test message"

    def test_custom_exit_code(self):
        """Test that custom exit codes can be set."""
        error = CharcoalError("test message", exit_code=42)
        assert error.exit_code == 42

    def test_inheritance(self):
        """Test that CharcoalError inherits from Exception."""
        error = CharcoalError("test")
        assert isinstance(error, Exception)


class TestExitFailedError:
    """Tests for ExitFailedError."""

    def test_message(self):
        """Test that custom message is preserved."""
        error = ExitFailedError("Something went wrong")
        assert str(error) == "Something went wrong"

    def test_inheritance(self):
        """Test that ExitFailedError inherits from CharcoalError."""
        error = ExitFailedError("test")
        assert isinstance(error, CharcoalError)


class TestNonInteractiveError:
    """Tests for NonInteractiveError."""

    def test_message(self):
        """Test that error message is correct."""
        error = NonInteractiveError()
        assert "Cannot perform interactive operation" in str(error)
        assert "non-interactive mode" in str(error)


class TestRebaseConflictError:
    """Tests for RebaseConflictError."""

    def test_message(self):
        """Test that error message is correct."""
        error = RebaseConflictError()
        assert "Hit a conflict during rebase" in str(error)


class TestPreconditionsFailedError:
    """Tests for PreconditionsFailedError."""

    def test_custom_message(self):
        """Test that custom message is preserved."""
        error = PreconditionsFailedError("Working directory must be clean")
        assert str(error) == "Working directory must be clean"


class TestConcurrentExecutionError:
    """Tests for ConcurrentExecutionError."""

    def test_message(self):
        """Test that error message is correct."""
        error = ConcurrentExecutionError()
        assert "Cannot run more than one Charcoal process" in str(error)


class TestDetachedError:
    """Tests for DetachedError."""

    def test_base_message(self):
        """Test base error message without extra context."""
        error = DetachedError()
        assert "Cannot perform this operation without a branch checked out" in str(
            error
        )

    def test_with_extra_message(self):
        """Test error message with additional context."""
        error = DetachedError("Please checkout a branch first")
        message = str(error)
        assert "Cannot perform this operation without a branch checked out" in message
        assert "Please checkout a branch first" in message


class TestNoBranchError:
    """Tests for NoBranchError."""

    def test_message_with_branch_name(self):
        """Test that branch name is included in error message."""
        error = NoBranchError("feature-branch")
        message = str(error)
        assert "Could not find branch" in message
        assert "feature-branch" in message


class TestUntrackedBranchError:
    """Tests for UntrackedBranchError."""

    def test_message_with_branch_name(self):
        """Test that branch name and suggestion are included."""
        error = UntrackedBranchError("my-feature")
        message = str(error)
        assert "Cannot perform this operation on untracked branch" in message
        assert "my-feature" in message
        assert "gt branch track" in message


class TestBadTrunkOperationError:
    """Tests for BadTrunkOperationError."""

    def test_message(self):
        """Test that error message is correct."""
        error = BadTrunkOperationError()
        assert "Cannot perform this operation on the trunk branch" in str(error)


class TestKilledError:
    """Tests for KilledError."""

    def test_message(self):
        """Test that error message is correct."""
        error = KilledError()
        assert "Killed Charcoal early" in str(error)


class TestBlockedDuringRebaseError:
    """Tests for BlockedDuringRebaseError."""

    def test_message(self):
        """Test that error message includes helpful information."""
        error = BlockedDuringRebaseError()
        message = str(error)
        assert "blocked during a rebase" in message
        assert "gt continue" in message


class TestNoGraphiteContinue:
    """Tests for NoGraphiteContinueError."""

    def test_base_message(self):
        """Test base message without suggestion."""
        error = NoGraphiteContinueError()
        assert "No Charcoal operation to continue" in str(error)

    def test_with_suggestion(self):
        """Test message with did-you-mean suggestion."""
        error = NoGraphiteContinueError(did_you_mean="gt rebase --continue")
        message = str(error)
        assert "No Charcoal operation to continue" in message
        assert "Did you mean" in message
        assert "gt rebase --continue" in message


class TestCommandFailedError:
    """Tests for CommandFailedError."""

    def test_basic_command_failure(self):
        """Test error message for a basic command failure."""
        error = CommandFailedError(
            command="git",
            args=["status"],
            status=1,
            stdout="",
            stderr="fatal: not a git repository",
        )
        message = str(error)
        assert "Command failed with error exit code 1" in message
        assert "git status" in message
        assert "fatal: not a git repository" in message

    def test_command_failure_with_errno(self):
        """Test error message with errno and code."""
        error = CommandFailedError(
            command="git",
            args=["clone", "repo"],
            status=128,
            stdout="",
            stderr="error",
            errno=2,
            code="ENOENT",
        )
        message = str(error)
        assert "ENOENT" in message
        assert "128" in message

    def test_attributes(self):
        """Test that error attributes are stored correctly."""
        error = CommandFailedError(
            command="git",
            args=["push"],
            status=1,
            stdout="output",
            stderr="error",
        )
        assert error.command == "git"
        assert error.cmd_args == ["push"]
        assert error.status == 1
        assert error.stdout == "output"
        assert error.stderr == "error"


class TestCommandKilledError:
    """Tests for CommandKilledError."""

    def test_message(self):
        """Test error message for killed command."""
        error = CommandKilledError(
            command="git",
            args=["rebase", "main"],
            signal="SIGTERM",
            stdout="",
            stderr="",
        )
        message = str(error)
        assert "Command killed with signal SIGTERM" in message
        assert "git rebase main" in message

    def test_attributes(self):
        """Test that error attributes are stored correctly."""
        error = CommandKilledError(
            command="git",
            args=["fetch"],
            signal="SIGKILL",
            stdout="fetching...",
            stderr="",
        )
        assert error.command == "git"
        assert error.cmd_args == ["fetch"]
        assert error.signal == "SIGKILL"
        assert error.stdout == "fetching..."


class TestErrorRaisingAndCatching:
    """Tests for raising and catching errors."""

    def test_catch_specific_error(self):
        """Test that specific errors can be caught."""
        with pytest.raises(NoBranchError) as exc_info:
            raise NoBranchError("test-branch")
        assert "test-branch" in str(exc_info.value)

    def test_catch_base_error(self):
        """Test that all custom errors can be caught as CharcoalError."""
        with pytest.raises(CharcoalError):
            raise UntrackedBranchError("test")

    def test_reraise_error(self):
        """Test that errors can be re-raised."""
        try:
            raise CommandFailedError(
                command="git", args=["status"], status=1, stdout="", stderr=""
            )
        except CommandFailedError as e:
            # Re-raise with same error
            with pytest.raises(CommandFailedError):
                raise e
