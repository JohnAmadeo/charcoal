"""Custom exception hierarchy for Charcoal.

This module defines all custom exceptions used throughout the Charcoal application.
Each exception class provides user-friendly error messages with colored output and
helpful suggestions for resolving issues.
"""


from charcoal.utils.terminal import cyan, yellow


class CharcoalError(Exception):
    """Base exception class for all Charcoal-specific errors.

    This base class ensures all Charcoal exceptions can be caught with a single
    exception type if needed. It also provides a common interface for exit codes
    and error formatting.
    """

    def __init__(self, message: str, exit_code: int = 1):
        """Initialize the error with a message and exit code.

        Args:
            message: The error message to display
            exit_code: The exit code to use when the CLI exits (default: 1)
        """
        super().__init__(message)
        self.exit_code = exit_code


class ExitFailedError(CharcoalError):
    """General failure with a custom message.

    This is a catch-all error for operations that fail without a more specific
    error type.
    """

    def __init__(self, message: str):
        """Initialize with a custom error message.

        Args:
            message: Description of what went wrong
        """
        super().__init__(message)


class NonInteractiveError(CharcoalError):
    """Raised when attempting an interactive operation in non-interactive mode.

    This error occurs when the application is running in a non-interactive
    environment (e.g., CI/CD pipeline, scripted execution) but an operation
    requires user input.
    """

    def __init__(self):
        super().__init__(
            "Cannot perform interactive operation in non-interactive mode."
        )


class RebaseConflictError(CharcoalError):
    """Raised when a conflict is encountered during a rebase operation.

    This error indicates that Git encountered conflicts while rebasing and
    manual intervention is required to resolve them.
    """

    def __init__(self):
        super().__init__("Hit a conflict during rebase.")


class PreconditionsFailedError(CharcoalError):
    """Raised when precondition checks fail before executing an operation.

    This error is used when the repository state or user input doesn't meet
    the requirements for a particular operation to proceed.
    """

    def __init__(self, message: str):
        """Initialize with a description of which preconditions failed.

        Args:
            message: Description of the failed preconditions
        """
        super().__init__(message)


class ConcurrentExecutionError(CharcoalError):
    """Raised when multiple Charcoal processes are detected running simultaneously.

    This error prevents race conditions by ensuring only one Charcoal process
    can modify the repository at a time.
    """

    def __init__(self):
        super().__init__("Cannot run more than one Charcoal process at once.")


class DetachedError(CharcoalError):
    """Raised when an operation requires a branch but HEAD is detached.

    This error occurs when the user is in a detached HEAD state (not on any
    branch) and attempts an operation that requires a checked-out branch.
    """

    def __init__(self, extra_msg: str | None = None):
        """Initialize with an optional additional message.

        Args:
            extra_msg: Optional additional context about the error
        """
        base_msg = "Cannot perform this operation without a branch checked out."
        if extra_msg:
            message = f"{base_msg}\n{extra_msg}"
        else:
            message = base_msg
        super().__init__(message)


class NoBranchError(CharcoalError):
    """Raised when a specified branch cannot be found.

    This error occurs when the user references a branch name that doesn't
    exist in the repository.
    """

    def __init__(self, branch_name: str):
        """Initialize with the name of the missing branch.

        Args:
            branch_name: The name of the branch that could not be found
        """
        super().__init__(f"Could not find branch {yellow(branch_name)}.")


class UntrackedBranchError(CharcoalError):
    """Raised when attempting an operation on a branch not tracked by Charcoal.

    This error occurs when the user tries to perform a Charcoal operation on
    a Git branch that hasn't been added to Charcoal's tracking system.
    """

    def __init__(self, branch_name: str):
        """Initialize with the name of the untracked branch.

        Args:
            branch_name: The name of the untracked branch
        """
        message = (
            f"Cannot perform this operation on untracked branch "
            f"{yellow(branch_name)}.\n"
            f"You can track it by specifying its parent with "
            f"{cyan('gt branch track')}."
        )
        super().__init__(message)


class BadTrunkOperationError(CharcoalError):
    """Raised when attempting an invalid operation on the trunk branch.

    This error prevents operations that shouldn't be performed on the main/trunk
    branch, such as deleting it or rebasing it.
    """

    def __init__(self):
        super().__init__("Cannot perform this operation on the trunk branch.")


class KilledError(CharcoalError):
    """Raised when the user manually kills the Charcoal process.

    This error is raised when the user interrupts execution (e.g., Ctrl+C)
    and allows for graceful cleanup.
    """

    def __init__(self):
        super().__init__("Killed Charcoal early.")


class BlockedDuringRebaseError(CharcoalError):
    """Raised when an operation is blocked because a rebase is in progress.

    This error prevents Charcoal operations while Git is in the middle of a
    rebase, ensuring the rebase completes before other operations proceed.
    """

    def __init__(self):
        message = (
            "This operation is blocked during a rebase.\n"
            f"You may still use git directly, and continue with {cyan('gt continue')}."
        )
        super().__init__(message)


class NoGraphiteContinueError(CharcoalError):
    """Raised when 'gt continue' is called but there's no operation to continue.

    This error occurs when the user tries to continue a Charcoal operation
    but no operation was interrupted or in progress.
    """

    def __init__(self, did_you_mean: str | None = None):
        """Initialize with an optional suggestion for what the user might have meant.

        Args:
            did_you_mean: Optional suggestion for the correct command
        """
        base_msg = "No Charcoal operation to continue."
        if did_you_mean:
            message = f"{base_msg}\nDid you mean {cyan(did_you_mean)}?"
        else:
            message = base_msg
        super().__init__(message)


class CommandFailedError(CharcoalError):
    """Raised when an external command (like git) fails with a non-zero exit code.

    This error captures the full context of a failed command execution, including
    the command that was run, its exit code, and any output it produced.
    """

    def __init__(
        self,
        command: str,
        args: list[str],
        status: int,
        stdout: str,
        stderr: str,
        errno: int | None = None,
        code: str | None = None,
    ):
        """Initialize with details about the failed command.

        Args:
            command: The command that was executed (e.g., 'git')
            args: The arguments passed to the command
            status: The exit status code
            stdout: Standard output from the command
            stderr: Standard error output from the command
            errno: Optional error number
            code: Optional error code string
        """
        parts = []

        if errno and code:
            parts.append(
                f"Command failed with error {code} ({errno}), exit code {status}:"
            )
        else:
            parts.append(f"Command failed with error exit code {status}:")

        parts.append(" ".join([command] + args))

        if stdout:
            parts.append(stdout)
        if stderr:
            parts.append(stderr)

        super().__init__("\n".join(parts))
        self.command = command
        self.cmd_args = args
        self.status = status
        self.stdout = stdout
        self.stderr = stderr
        self.errno = errno
        self.code = code


class CommandKilledError(CharcoalError):
    """Raised when an external command is killed by a signal.

    This error occurs when a subprocess (like git) is terminated by a signal
    (e.g., SIGTERM, SIGKILL) rather than exiting normally.
    """

    def __init__(
        self,
        command: str,
        args: list[str],
        signal: str,
        stdout: str,
        stderr: str,
    ):
        """Initialize with details about the killed command.

        Args:
            command: The command that was executed (e.g., 'git')
            args: The arguments passed to the command
            signal: The signal that killed the command
            stdout: Standard output from the command
            stderr: Standard error output from the command
        """
        parts = [
            f"Command killed with signal {signal}:",
            " ".join([command] + args),
        ]

        if stdout:
            parts.append(stdout)
        if stderr:
            parts.append(stderr)

        super().__init__("\n".join(parts))
        self.command = command
        self.cmd_args = args
        self.signal = signal
        self.stdout = stdout
        self.stderr = stderr
