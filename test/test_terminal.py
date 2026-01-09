"""Tests for terminal utilities."""

from charcoal.utils.terminal import bold, cyan, dim, green, red, yellow


class TestColorFunctions:
    """Tests for terminal color formatting functions."""

    def test_yellow(self):
        """Test yellow color formatting."""
        result = yellow("test")
        # The result should contain the text
        assert "test" in result

    def test_cyan(self):
        """Test cyan color formatting."""
        result = cyan("test")
        assert "test" in result

    def test_red(self):
        """Test red color formatting."""
        result = red("test")
        assert "test" in result

    def test_green(self):
        """Test green color formatting."""
        result = green("test")
        assert "test" in result

    def test_bold(self):
        """Test bold style formatting."""
        result = bold("test")
        assert "test" in result

    def test_dim(self):
        """Test dim style formatting."""
        result = dim("test")
        assert "test" in result

    def test_empty_string(self):
        """Test that empty strings are handled correctly."""
        assert yellow("") == ""
        assert cyan("") == ""

    def test_multiline_text(self):
        """Test that multiline text is handled correctly."""
        text = "line1\\nline2\\nline3"
        result = yellow(text)
        # Should contain the text
        assert "line1" in result or "line1\\nline2\\nline3" in result

    def test_special_characters(self):
        """Test that special characters are handled correctly."""
        special = "test@#$%^&*()"
        result = cyan(special)
        # Should contain the text (may have escape sequences)
        assert "test" in result
