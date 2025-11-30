# mcp/core/types.py
"""Type definitions for MCP system"""

from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from enum import Enum
import json


class ParameterType(str, Enum):
    """Valid parameter types"""
    STRING = "string"
    INTEGER = "integer"
    NUMBER = "number"
    BOOLEAN = "boolean"
    ARRAY = "array"
    OBJECT = "object"


class ConnectorType(str, Enum):
    """Valid connector types"""
    HTTP = "http"
    API = "api"
    SERVICE = "service"
    BUILTIN = "builtin"


@dataclass
class ParameterValidation:
    """Validation rules for parameters"""
    min: Optional[Union[int, float]] = None
    max: Optional[Union[int, float]] = None
    pattern: Optional[str] = None
    min_length: Optional[int] = None
    max_length: Optional[int] = None
    enum: Optional[List[Any]] = None


@dataclass
class ToolParameter:
    """Tool parameter definition with enhanced context"""
    name: str
    type: str
    description: str
    required: bool = False
    default: Any = None
    validation: Optional[ParameterValidation] = None
    
    # Enhanced context for LLMs
    examples: Optional[List[str]] = None
    help_text: Optional[str] = None
    related_fields: Optional[List[str]] = None
    depends_on: Optional[List[str]] = None


@dataclass
class HandlerConfig:
    """Handler configuration for different connector types"""
    type: str  # http, api, service, builtin
    method: Optional[str] = None  # HTTP method or function name
    path: Optional[str] = None  # HTTP path or module path
    module: Optional[str] = None  # Python module for API connector
    class_name: Optional[str] = None  # Python class for API connector
    function: Optional[str] = None  # Function name
    service_url: Optional[str] = None  # Service URL
    
    # Request mapping
    path_params: Optional[Dict[str, str]] = None
    query_params: Optional[Dict[str, str]] = None
    body_params: Optional[Dict[str, str]] = None
    headers: Optional[Dict[str, str]] = None
    
    # Response handling
    response_field: Optional[str] = None  # Extract specific field from response
    transform: Optional[Dict[str, Any]] = None  # Response transformation rules


@dataclass
class ToolUsageExample:
    """Example of tool usage"""
    description: str
    parameters: Dict[str, Any]
    expected_output_description: str
    use_case: str
    business_value: str


@dataclass
class ToolDependency:
    """Tool dependency information"""
    name: str
    type: str  # database, cache, service, external_api
    required: bool
    description: str
    fallback_available: bool = False


@dataclass
class ToolDefinition:
    """Complete tool definition with enhanced context for LLMs"""
    
    # Basic identification
    id: str
    name: str
    description: str
    category: str
    
    # Status
    enabled: bool = True
    version: str = "1.0.0"
    
    # Parameters
    parameters: List[ToolParameter] = field(default_factory=list)
    
    # Handler configuration
    handler: HandlerConfig = field(default_factory=lambda: HandlerConfig(type="http"))
    
    # Enhanced context for LLMs
    long_description: str = ""
    use_cases: List[str] = field(default_factory=list)
    examples: List[ToolUsageExample] = field(default_factory=list)
    related_tools: List[str] = field(default_factory=list)
    dependencies: List[ToolDependency] = field(default_factory=list)
    
    # Output information
    output_description: str = ""
    output_schema: Optional[Dict[str, Any]] = None
    
    # Metadata
    tags: List[str] = field(default_factory=list)
    permissions: Optional[Dict[str, Any]] = None
    rate_limit: Optional[int] = None  # requests per minute
    cache_ttl: Optional[int] = None  # seconds
    timeout: int = 30  # seconds
    
    # Project/ownership
    project: Optional[str] = None
    owner: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    
    def to_mcp_tool_schema(self) -> Dict[str, Any]:
        """Convert to MCP tool schema format"""
        properties = {}
        required = []
        
        for param in self.parameters:
            properties[param.name] = {
                "type": param.type,
                "description": param.description,
            }
            
            if param.examples:
                properties[param.name]["examples"] = param.examples
            
            if param.validation:
                if param.validation.enum:
                    properties[param.name]["enum"] = param.validation.enum
                if param.validation.min is not None:
                    properties[param.name]["minimum"] = param.validation.min
                if param.validation.max is not None:
                    properties[param.name]["maximum"] = param.validation.max
            
            if param.required:
                required.append(param.name)
        
        return {
            "name": self.name,
            "description": self.long_description or self.description,
            "inputSchema": {
                "type": "object",
                "properties": properties,
                "required": required,
            },
        }
    
    def to_llm_context(self) -> Dict[str, Any]:
        """Generate rich context for LLM understanding"""
        return {
            "id": self.id,
            "name": self.name,
            "short_description": self.description,
            "detailed_description": self.long_description,
            "category": self.category,
            "use_cases": self.use_cases,
            "examples": [
                {
                    "description": ex.description,
                    "parameters": ex.parameters,
                    "use_case": ex.use_case,
                    "business_value": ex.business_value,
                }
                for ex in self.examples
            ],
            "parameters": [
                {
                    "name": param.name,
                    "type": param.type,
                    "description": param.description,
                    "required": param.required,
                    "examples": param.examples,
                    "help_text": param.help_text,
                    "related_fields": param.related_fields,
                    "depends_on": param.depends_on,
                }
                for param in self.parameters
            ],
            "output": {
                "description": self.output_description,
                "schema": self.output_schema,
            },
            "related_tools": self.related_tools,
            "tags": self.tags,
            "rate_limit": self.rate_limit,
            "timeout": self.timeout,
        }


@dataclass
class ConnectorRequest:
    """Request to connector for tool execution"""
    tool_id: str
    tool_name: str
    parameters: Dict[str, Any]
    handler_config: HandlerConfig


@dataclass
class ConnectorResponse:
    """Response from connector"""
    success: bool
    data: Any = None
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    execution_time_ms: Optional[float] = None
