"""FastMCP wrapper that stamps agent task metadata on MCP tools."""

from brawler_mcp_server.server import BrawlerMCP
from brawler_mcp_server.utils import META_NAMESPACE, AgentTask, task_from_meta, tool_task, tools_for_task

__all__ = [
    'META_NAMESPACE',
    'AgentTask',
    'BrawlerMCP',
    'task_from_meta',
    'tool_task',
    'tools_for_task',
]
