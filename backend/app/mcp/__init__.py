"""FastMCP server and MCP client integration for SeaGuide."""

from app.mcp.server import call_mcp_tool, discover_mcp_tools, mcp

__all__ = ["call_mcp_tool", "discover_mcp_tools", "mcp"]
