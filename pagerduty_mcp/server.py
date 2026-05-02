import logging
from collections.abc import Callable

import typer
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from pagerduty_mcp.tools import all_tools, read_tools, write_tools
from pagerduty_mcp.context import ContextResolver
from pagerduty_mcp.context.application_context_strategy import ApplicationContextStrategy

logging.basicConfig(level=logging.WARNING)


app = typer.Typer()

MCP_SERVER_INSTRUCTIONS = """
When the user asks for information about their resources, first get the user data and scope any
requests using the user id.

READ operations are safe to use, but be cautious with WRITE operations as they can modify the
live environment. Always confirm with the user before using any tool marked as destructive.
"""

# The set of all valid tool names, derived from the tool functions themselves so it
# stays automatically in sync whenever tools are added or removed.
VALID_TOOL_NAMES: frozenset[str] = frozenset(t.__name__ for t in all_tools)


def _parse_enabled_tools(raw: str | None) -> frozenset[str] | None:
    """Parse and validate the comma-separated enabled-tools string.

    Args:
        raw: Comma-separated tool names, or None to indicate no filtering.

    Returns:
        A frozenset of validated tool names to enable, or None if no filtering
        was requested (i.e. all tools should be registered as normal).

    Raises:
        typer.BadParameter: If any supplied name does not match a known tool.
    """
    requested = frozenset(name.strip() for name in raw.split(",") if name.strip()) if raw else frozenset()
    if not requested:
        return None
    invalid = requested - VALID_TOOL_NAMES
    if invalid:
        sorted_valid = ", ".join(sorted(VALID_TOOL_NAMES))
        sorted_invalid = ", ".join(sorted(invalid))
        raise typer.BadParameter(
            f"Unknown tool names: {sorted_invalid}. Valid tool names are: {sorted_valid}"
        )
    return requested


def add_read_only_tool(mcp_instance: FastMCP, tool: Callable) -> None:
    """Add a read-only tool with appropriate safety annotations.

    Args:
        mcp_instance: The MCP server instance
        tool: The tool function to add
    """
    mcp_instance.add_tool(
        tool,
        annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True),
    )


def add_write_tool(mcp_instance: FastMCP, tool: Callable) -> None:
    """Add a write tool with appropriate safety annotations that indicate it's dangerous.

    Args:
        mcp_instance: The MCP server instance
        tool: The tool function to add
    """
    mcp_instance.add_tool(
        tool,
        annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=False),
    )


@app.command()
def run(
    *,
    enable_write_tools: bool = False,
    enabled_tools: str | None = typer.Option(
        None,
        "--enabled-tools",
        help=(
            "Comma-separated allowlist of tool names to register. "
            "When set, only the listed tools are exposed regardless of read/write status. "
            "--enable-write-tools is still required for any write tools in the list. "
            f"Valid names: {', '.join(sorted(VALID_TOOL_NAMES))}"
        ),
    ),
) -> None:
    """Run the MCP server with the specified configuration.

    Args:
        enable_write_tools: Flag to enable write tools
        enabled_tools: Optional comma-separated allowlist of tool names to register
    """
    allowed = _parse_enabled_tools(enabled_tools)

    ContextResolver.set_strategy(ApplicationContextStrategy())

    mcp = FastMCP(
        "PagerDuty MCP Server",
        instructions=MCP_SERVER_INSTRUCTIONS,
    )

    for tool in read_tools:
        if allowed is None or tool.__name__ in allowed:
            add_read_only_tool(mcp, tool)

    if enable_write_tools:
        for tool in write_tools:
            if allowed is None or tool.__name__ in allowed:
                add_write_tool(mcp, tool)

    mcp.run()
