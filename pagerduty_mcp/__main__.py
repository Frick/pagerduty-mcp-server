from pagerduty_mcp.server import app


def main():
    """Main entry point for the pagerduty-mcp command."""
    print(
        "Starting PagerDuty MCP Server. "
        "Use --enable-write-tools to enable write tools. "
        "Use --enabled-tools to restrict which tools are registered."
    )
    app()


if __name__ == "__main__":
    main()
