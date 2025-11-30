"""
HTTP Server for MCP Tools with Modular Registry

This FastAPI server exposes MCP tools over HTTP protocol using a configuration-driven registry.
Allows calling MCP tools via REST API with rich LLM context support.

Endpoints:
  GET  /mcp/tools              - List all available tools with metadata
  GET  /mcp/tools/{id}         - Get tool details
  GET  /mcp/tools/{id}/context - Get LLM-friendly context for a tool
  POST /mcp/call-tool          - Call a tool by name with arguments
  GET  /mcp/schema             - Get all tools schema for LLM understanding
"""

import asyncio
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
import httpx

# Import modular MCP components
from mcp.core.registry import ToolRegistry
from mcp.core.executor import ToolExecutor, ConnectorFactory
from mcp.connectors.http_connector import HTTPConnector

# ============================================================================
# FASTAPI APP SETUP
# ============================================================================

app = FastAPI(
    title="MCP HTTP Server",
    description="HTTP interface for MCP tools with configuration-driven registry",
    version="3.0.0"
)

# ============================================================================
# REGISTRY AND EXECUTOR INITIALIZATION
# ============================================================================

# Register the HTTP connector
ConnectorFactory.register("http", HTTPConnector)

# Initialize the tool registry
try:
    registry = ToolRegistry(Path("mcp/config"))
    registry.load_configuration()
    executor = ToolExecutor(registry)
    print("✓ Tool registry initialized with configuration-driven system")
except Exception as e:
    print(f"Warning: Could not load registry: {e}")
    print("Falling back to legacy system...")
    registry = None
    executor = None


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def ensure_registry():
    """Ensure registry is initialized, raise HTTPException if not."""
    if registry is None or executor is None:
        raise HTTPException(
            status_code=503,
            detail="Tool registry not initialized. Check MCP configuration."
        )


# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class ToolCallRequest(BaseModel):
    """Request to call an MCP tool."""
    name: str
    arguments: Optional[Dict[str, Any]] = {}


class ToolCallResponse(BaseModel):
    """Response from calling an MCP tool."""
    success: bool
    result: Any
    error: Optional[str] = None


# ============================================================================
# HTTP ENDPOINTS
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "MCP HTTP Server",
        "version": "3.0.0"
    }


@app.get("/mcp/tools")
async def list_tools():
    """List all available MCP tools with metadata."""
    ensure_registry()
    tools = registry.list_tools()
    return {
        "tools": [
            {
                "id": tool.id,
                "name": tool.name,
                "description": tool.description,
                "category": tool.category,
                "tags": tool.tags
            }
            for tool in tools
        ],
        "total": len(tools)
    }


@app.get("/mcp/tools/{tool_id}")
async def get_tool_details(tool_id: str):
    """Get detailed information about a specific tool."""
    ensure_registry()
    tool = registry.get_tool(tool_id)
    if not tool:
        raise HTTPException(status_code=404, detail=f"Tool '{tool_id}' not found")
    
    return tool.to_mcp_tool_schema()


@app.get("/mcp/tools/{tool_id}/context")
async def get_tool_context(tool_id: str):
    """Get LLM-friendly context for a tool."""
    ensure_registry()
    tool = registry.get_tool(tool_id)
    if not tool:
        raise HTTPException(status_code=404, detail=f"Tool '{tool_id}' not found")
    
    return tool.to_llm_context()


@app.get("/mcp/schema")
async def get_all_tools_schema():
    """Get all tools schema for LLM understanding."""
    ensure_registry()
    return registry.get_all_tools_llm_context()


@app.post("/mcp/call-tool")
async def call_tool(request: ToolCallRequest) -> ToolCallResponse:
    """Call an MCP tool with provided arguments."""
    ensure_registry()
    try:
        result = await executor.execute_tool(request.name, request.arguments or {})
        return ToolCallResponse(
            success=True,
            result=result
        )
    except Exception as e:
        return ToolCallResponse(
            success=False,
            result=None,
            error=str(e)
        )


# ============================================================================
# ROOT ENDPOINT
# ============================================================================

@app.get("/")
async def root():
    """Root endpoint with API information."""
    ensure_registry()
    tools_count = len(registry.list_tools())
    return {
        "name": "MCP HTTP Server",
        "description": "HTTP interface for MCP tools with configuration-driven registry",
        "version": "3.0.0",
        "tools": {
            "total": tools_count,
            "list_endpoint": "/mcp/tools",
            "schema_endpoint": "/mcp/schema",
            "call_endpoint": "POST /mcp/call-tool"
        },
        "endpoints": {
            "health": "GET /health",
            "tools": "GET /mcp/tools",
            "tool_details": "GET /mcp/tools/{id}",
            "tool_context": "GET /mcp/tools/{id}/context (for LLMs)",
            "schema": "GET /mcp/schema (all tools for LLMs)",
            "call_tool": "POST /mcp/call-tool"
        },
        "docs": "/docs",
        "redoc": "/redoc",
        "info": "This is a dynamic MCP server. All tools are defined in configuration files, not hardcoded. To add new tools, edit the YAML configs in projects/ directory."
    }


# ============================================================================
# STARTUP/SHUTDOWN
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Log startup and initialize registry."""
    try:
        if registry:
            tools = registry.list_tools()
            print("✅ MCP HTTP Server started successfully!")
            print(f"📊 Loaded {len(tools)} tools from configuration")
            print("🌐 Available at: http://localhost:8001")
            print("📚 API docs: http://localhost:8001/docs")
            print("🔧 Tool context for LLMs: GET /mcp/tools/{id}/context")
            print("📖 All tools schema: GET /mcp/schema")
        else:
            print("⚠️  Warning: Registry not initialized")
    except Exception as e:
        print(f"⚠️  Warning: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,
        log_level="info"
    )
