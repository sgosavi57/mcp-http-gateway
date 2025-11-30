#!/bin/bash
# run.sh - Start the MCP Server

echo "Starting MCP Server on port 8001..."
echo "Tools will be loaded from:"
echo "  - mcp/config/tools.yaml"
echo "  - projects/*/config.yaml"
echo ""
echo "API Documentation:"
echo "  - All Tools: http://localhost:8001/mcp/tools"
echo "  - Tool Schema: http://localhost:8001/mcp/schema"
echo "  - Call Tool: POST http://localhost:8001/mcp/call-tool"
echo ""

# Install dependencies if not already installed
if ! python -c "import fastapi" 2>/dev/null; then
    echo "Installing dependencies..."
    pip install -r requirements.txt
fi

# Run the server
python -m uvicorn mcp_http_server:app --reload --port 8001
