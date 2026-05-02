"""Unit tests for server-level tool filtering logic."""

import unittest

import typer

from pagerduty_mcp.server import VALID_TOOL_NAMES, _parse_enabled_tools
from pagerduty_mcp.tools import all_tools, read_tools, write_tools


class TestValidToolNames(unittest.TestCase):
    """VALID_TOOL_NAMES is derived from all_tools and stays in sync."""

    def test_contains_all_tool_names(self):
        expected = frozenset(t.__name__ for t in all_tools)
        self.assertEqual(VALID_TOOL_NAMES, expected)

    def test_includes_known_read_tools(self):
        for tool in read_tools:
            self.assertIn(tool.__name__, VALID_TOOL_NAMES)

    def test_includes_known_write_tools(self):
        for tool in write_tools:
            self.assertIn(tool.__name__, VALID_TOOL_NAMES)

    def test_no_duplicates(self):
        all_names = [t.__name__ for t in all_tools]
        self.assertEqual(len(all_names), len(set(all_names)), "Duplicate tool names detected")


class TestParseEnabledTools(unittest.TestCase):
    """_parse_enabled_tools parses, validates, and returns the allowlist."""

    def test_none_returns_none(self):
        self.assertIsNone(_parse_enabled_tools(None))

    def test_empty_string_returns_none(self):
        self.assertIsNone(_parse_enabled_tools(""))

    def test_whitespace_only_returns_none(self):
        self.assertIsNone(_parse_enabled_tools("   "))

    def test_single_valid_tool(self):
        result = _parse_enabled_tools("list_incidents")
        self.assertEqual(result, frozenset({"list_incidents"}))

    def test_multiple_valid_tools(self):
        result = _parse_enabled_tools("list_incidents,get_incident,list_log_entries")
        self.assertEqual(result, frozenset({"list_incidents", "get_incident", "list_log_entries"}))

    def test_whitespace_around_names_is_stripped(self):
        result = _parse_enabled_tools("  list_incidents , get_incident  ")
        self.assertEqual(result, frozenset({"list_incidents", "get_incident"}))

    def test_returns_frozenset(self):
        result = _parse_enabled_tools("list_incidents")
        self.assertIsInstance(result, frozenset)

    def test_single_invalid_tool_raises(self):
        with self.assertRaises(typer.BadParameter) as ctx:
            _parse_enabled_tools("not_a_real_tool")
        self.assertIn("not_a_real_tool", str(ctx.exception))

    def test_multiple_invalid_tools_raises(self):
        with self.assertRaises(typer.BadParameter) as ctx:
            _parse_enabled_tools("fake_tool,another_fake")
        msg = str(ctx.exception)
        self.assertIn("fake_tool", msg)
        self.assertIn("another_fake", msg)

    def test_mix_of_valid_and_invalid_raises(self):
        with self.assertRaises(typer.BadParameter) as ctx:
            _parse_enabled_tools("list_incidents,not_real")
        msg = str(ctx.exception)
        # The invalid name appears in the "Unknown tool names" section
        self.assertIn("not_real", msg)
        # The valid name does NOT appear in the invalid names list
        self.assertIn("Unknown tool names: not_real", msg)

    def test_error_message_lists_valid_names(self):
        with self.assertRaises(typer.BadParameter) as ctx:
            _parse_enabled_tools("bad_tool")
        # Should mention at least a few known tools in the error
        msg = str(ctx.exception)
        self.assertIn("list_incidents", msg)

    def test_all_valid_tool_names_accepted(self):
        """Every tool name in VALID_TOOL_NAMES should parse without error."""
        for name in VALID_TOOL_NAMES:
            result = _parse_enabled_tools(name)
            self.assertEqual(result, frozenset({name}))

    def test_write_tool_name_is_valid(self):
        """Write tool names are valid even without --enable-write-tools.
        Filtering is separate from write-tool gating."""
        result = _parse_enabled_tools("create_incident")
        self.assertEqual(result, frozenset({"create_incident"}))


if __name__ == "__main__":
    unittest.main()
