# mcp/__init__.py
"""MCP - Configuration-driven Tool Registry System"""

from mcp.core.types import ToolDefinition
from mcp.core.registry import ToolRegistry
from mcp.core.executor import ToolExecutor, ConnectorFactory
from mcp.core.connector import BaseConnector

__all__ = [
    "ToolDefinition",
    "ToolRegistry",
    "ToolExecutor",
    "ConnectorFactory",
    "BaseConnector",
]

__version__ = "3.0.0"
