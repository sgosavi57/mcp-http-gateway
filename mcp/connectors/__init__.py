# mcp/connectors/__init__.py
"""Connector implementations for different backend types"""

from mcp.connectors.http_connector import HTTPConnector

__all__ = ["HTTPConnector"]
