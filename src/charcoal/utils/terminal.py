"""Terminal utilities for colored and formatted output.

This module provides helper functions for formatting terminal output with colors
and styles, similar to the chalk library in the TypeScript version.
"""

from io import StringIO

from rich.console import Console
from rich.text import Text

# Create a console instance for rendering (with no color if testing)
_console = Console(file=StringIO(), force_terminal=True)


def yellow(text: str) -> str:
    """Format text in yellow color.

    Args:
        text: The text to format

    Returns:
        Formatted text string with ANSI color codes
    """
    styled_text = Text(text, style="yellow")
    with _console.capture() as capture:
        _console.print(styled_text, end="")
    return capture.get()


def cyan(text: str) -> str:
    """Format text in cyan color.

    Args:
        text: The text to format

    Returns:
        Formatted text string with ANSI color codes
    """
    styled_text = Text(text, style="cyan")
    with _console.capture() as capture:
        _console.print(styled_text, end="")
    return capture.get()


def red(text: str) -> str:
    """Format text in red color.

    Args:
        text: The text to format

    Returns:
        Formatted text string with ANSI color codes
    """
    styled_text = Text(text, style="red")
    with _console.capture() as capture:
        _console.print(styled_text, end="")
    return capture.get()


def green(text: str) -> str:
    """Format text in green color.

    Args:
        text: The text to format

    Returns:
        Formatted text string with ANSI color codes
    """
    styled_text = Text(text, style="green")
    with _console.capture() as capture:
        _console.print(styled_text, end="")
    return capture.get()


def bold(text: str) -> str:
    """Format text in bold style.

    Args:
        text: The text to format

    Returns:
        Formatted text string with ANSI style codes
    """
    styled_text = Text(text, style="bold")
    with _console.capture() as capture:
        _console.print(styled_text, end="")
    return capture.get()


def dim(text: str) -> str:
    """Format text in dim style.

    Args:
        text: The text to format

    Returns:
        Formatted text string with ANSI style codes
    """
    styled_text = Text(text, style="dim")
    with _console.capture() as capture:
        _console.print(styled_text, end="")
    return capture.get()
