# MCP Server - Independent Model Context Protocol Server

A self-contained, configuration-driven Model Context Protocol (MCP) server for exposing tools and APIs to LLMs like Claude and GPT-4.

## Overview

This is a **completely independent** MCP server that:
- Runs on port 8001
- Uses **YAML-based configuration** for tool definitions (no code changes needed!)
- Supports **multiple connector types** (HTTP, extensible for others)
- Provides **rich LLM context** for each tool
- Has **zero coupling** with backend services
- Enables **dynamic tool discovery** and registration

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Server

```bash
python -m uvicorn mcp_http_server:app --reload --port 8001
```

Server will be available at: `http://localhost:8001`

### 3. Verify Tools Are Loaded

```bash
# List all tools
curl http://localhost:8001/mcp/tools

# Get LLM context for a specific tool
curl http://localhost:8001/mcp/tools/{tool_id}/context

# Get complete schema for all tools
curl http://localhost:8001/mcp/schema
```

## Project Structure

```
mcp-server/
├── mcp/
│   ├── __init__.py                    # Package initialization
│   ├── core/
│   │   ├── __init__.py                # Core exports
│   │   ├── types.py                   # Type definitions with LLM context
│   │   ├── registry.py                # Tool registry & config loading
│   │   ├── connector.py               # Base connector interface
│   │   └── executor.py                # Tool executor & connector factory
│   ├── connectors/
│   │   ├── __init__.py                # Connector exports
│   │   └── http_connector.py          # HTTP REST connector
│   └── config/
│       └── tools.yaml                 # Master configuration
├── projects/
│   └── map_data/
│       └── config.yaml                # Map data tools definition
├── mcp_http_server.py                 # FastAPI HTTP server
├── requirements.txt                   # Python dependencies
└── README.md                          # This file
```

## Configuration Files

### Master Configuration (`mcp/config/tools.yaml`)

Controls global settings and project registration:
- Global timeouts and cache settings
- Project definitions and connector configuration
- Built-in tools (e.g., system_health)
- Tool aliases and categories

### Project Configuration (`projects/map_data/config.yaml`)

Defines all tools for a specific project:
- 11 Map Data tools for wells, rigs, plays, storage, geological data
- Full parameter definitions with validation
- Use cases and examples for LLM context
- Dependencies and rate limits

## API Endpoints

All endpoints are **dynamic** - no hardcoded tool routes!

### System

- **GET** `/` - Server info
- **GET** `/health` - System health

### Tools Management

- **GET** `/mcp/tools` - List all tools
- **GET** `/mcp/tools/{tool_id}` - Get tool details
- **GET** `/mcp/tools/{tool_id}/context` - Get LLM context for tool

### Schema & Execution

- **GET** `/mcp/schema` - Complete schema for all tools (for LLM context)
- **POST** `/mcp/call-tool` - Execute any tool with parameters

### Example Requests

```bash
# List all tools
curl http://localhost:8001/mcp/tools

# Get tool details
curl http://localhost:8001/mcp/tools/get_wells

# Get LLM context
curl http://localhost:8001/mcp/tools/get_wells/context

# Execute a tool
curl -X POST http://localhost:8001/mcp/call-tool \
  -H "Content-Type: application/json" \
  -d '{
    "tool_id": "get_wells",
    "parameters": {
      "limit": 10,
      "status": "Active"
    }
  }'
```

## Adding New Tools

### Option 1: Add to Existing Project

Edit `projects/map_data/config.yaml` and add a tool definition:

```yaml
- id: "new_tool_id"
  name: "new_tool_name"
  category: "category_name"
  description: "Short description"
  long_description: |
    Longer description for LLM understanding...
  
  use_cases:
    - "Use case 1"
    - "Use case 2"
  
  parameters:
    - name: "param1"
      type: "string"
      description: "Parameter description"
      required: true
      examples: ["example1", "example2"]
  
  handler:
    type: "http"
    method: "GET"
    path: "/api/v1/endpoint"
    query_params:
      param1: "param1"
  
  examples:
    - description: "Example usage"
      parameters:
        param1: "value"
      expected_output_description: "What to expect"
      use_case: "Why you'd use this"
      business_value: "Business impact"
  
  related_tools: ["other_tool_id"]
  rate_limit: 100
  cache_ttl: 300
```

Restart the server - new tool loads automatically!

### Option 2: Create New Project

1. Create directory: `projects/my_project/`
2. Create `projects/my_project/config.yaml` with your tools
3. Register in `mcp/config/tools.yaml`:

```yaml
projects:
  - name: "my_project"
    description: "My project description"
    config_file: "projects/my_project/config.yaml"
    connector_type: "http"
    connector_config:
      base_url: "http://your-api-url:port"
```

Restart server - all new project tools available!

## Connector Types

### HTTP Connector (Default)

For REST APIs. Supports:
- Path, query, and body parameters
- Bearer token authentication
- Parameter validation
- Error handling

Configuration:
```yaml
connector_type: "http"
connector_config:
  base_url: "http://localhost:8000"
  timeout: 30
  headers:
    Content-Type: "application/json"
  auth_type: "bearer"  # Optional
  auth_config:
    token: "your-token"
```

### Adding Custom Connectors

1. Create class in `mcp/connectors/` extending `BaseConnector`
2. Implement `execute()` and `validate_config()` methods
3. Register in `mcp/core/executor.py` ConnectorFactory
4. Use in YAML configuration

## Parameter Validation

Tools support rich parameter definitions with:
- **Type validation**: string, integer, boolean, number, array, object
- **Enumerations**: Restrict to specific values
- **Range validation**: min/max for numbers
- **Required/optional**: Mark parameters as required
- **Default values**: Provide sensible defaults
- **Help text**: Guide LLM on parameter usage
- **Examples**: Show typical values
- **Dependencies**: Indicate related fields

Example:
```yaml
parameters:
  - name: "status"
    type: "string"
    required: false
    validation:
      enum: ["Active", "Inactive", "Suspended"]
    examples: ["Active", "Inactive"]
    help_text: "Filter by well status"
```

## LLM Context

Each tool provides rich context for LLMs:

```bash
curl http://localhost:8001/mcp/tools/get_wells/context
```

Returns:
- Full tool description and long description
- All use cases and real-world examples
- Parameter descriptions with validation rules
- Output format and expected results
- Related tools for cross-tool workflows
- Business value and impact metrics

## Caching

Tools support configurable caching:
```yaml
cache_ttl: 300  # Cache for 5 minutes
rate_limit: 100  # 100 requests per time window
```

Cache keys include tool ID and parameters for accuracy.

## Error Handling

The server provides detailed error responses:
- Parameter validation errors with helpful messages
- Connector errors with debugging info
- Timeout and rate limit violations
- Configuration errors with file path info

## Development

### Running in Development Mode

```bash
python -m uvicorn mcp_http_server:app --reload --port 8001
```

Changes to configuration files are detected and reloaded automatically.

### Running in Production

```bash
python -m uvicorn mcp_http_server:app --host 0.0.0.0 --port 8001 --workers 4
```

## Debugging

Check server health and connector status:
```bash
curl http://localhost:8001/health

# With detailed metrics
curl http://localhost:8001/health?detailed=true
```

View logs for configuration loading issues and execution details.

## Configuration Validation

Tools are validated at startup for:
- Required configuration sections
- Parameter type consistency
- Handler configuration completeness
- Connector availability

Validation errors are reported with clear messages and file locations.

## Extending the System

### Custom Handlers

Create project-specific handler functions:
```python
# In projects/my_project/handlers.py
async def my_handler(params):
    return {"result": "value"}
```

Reference in YAML:
```yaml
handler:
  type: "custom"
  function: "projects.my_project.handlers.my_handler"
```

### Middleware & Hooks

Add authentication, logging, or monitoring via FastAPI middleware in `mcp_http_server.py`.

### Multi-Connector Workflows

Use multiple connectors for the same project:
- Different endpoints for different tools
- Fallback connectors for reliability
- Load balancing across backends

## Testing

### Unit Tests

```bash
# Run tests (create tests/ directory with pytest files)
pytest tests/
```

### Integration Tests

Test against running server:
```bash
# In one terminal
python -m uvicorn mcp_http_server:app --port 8001

# In another
python scripts/test_tools.py
```

## Performance Considerations

- **Caching**: Enable for frequently used tools
- **Rate limiting**: Protect backend services
- **Timeouts**: Prevent hanging requests
- **Pagination**: Use limit/skip for large result sets
- **Worker processes**: Use multiple workers in production

## Security

- **Authentication**: Configure connector auth
- **Rate limiting**: Per-tool configuration
- **Parameter validation**: Prevent injection attacks
- **CORS**: Configure in FastAPI if needed
- **HTTPS**: Use reverse proxy (nginx, etc.) in production

## Troubleshooting

### Only 1 Tool Loading Instead of 11

**Problem**: Registry loads only `system_health` tool

**Solution**: Check configuration file paths:
1. Verify `mcp/config/tools.yaml` exists
2. Verify `projects/map_data/config.yaml` exists
3. Check registry debug logs
4. Ensure path resolution from working directory

### Tools Not Executing

**Problem**: Tool calls fail with connector errors

**Solution**: 
1. Check backend service is running (localhost:8000)
2. Verify connector configuration (base_url, auth)
3. Test backend endpoint directly: `curl http://localhost:8000/api/v1/wells`
4. Check server logs for detailed errors

### Configuration Not Reloading

**Problem**: Changes to YAML don't appear

**Solution**:
1. Restart server: `Ctrl+C` then run again
2. Check for YAML syntax errors
3. Verify file permissions

## Future Enhancements

- WebSocket support for streaming responses
- Authentication provider integration
- Advanced caching with Redis
- Tool versioning and backwards compatibility
- GraphQL support
- OpenAPI/Swagger documentation
- Analytics and usage metrics
- Tool marketplace for sharing

## License

Proprietary - Map Data Backend

## Support

For issues or questions, check logs in `logs/` directory or contact the development team.
