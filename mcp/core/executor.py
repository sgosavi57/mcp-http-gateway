# mcp/core/executor.py
"""Tool executor and connector factory"""

from typing import Dict, Any, Optional
import logging
import time
from mcp.core.registry import ToolRegistry
from mcp.core.connector import BaseConnector
from mcp.core.types import ConnectorRequest, ConnectorResponse, ToolDefinition

logger = logging.getLogger(__name__)


class ConnectorFactory:
    """Factory for creating and managing connectors"""

    _connectors: Dict[str, type] = {}

    @classmethod
    def register(cls, connector_type: str, connector_class: type):
        """Register a connector type"""
        cls._connectors[connector_type] = connector_class
        logger.info(f"✓ Registered connector: {connector_type}")

    @classmethod
    def create(cls, connector_type: str, config: Dict) -> BaseConnector:
        """Create a connector instance"""
        ConnectorClass = cls._connectors.get(connector_type)
        if not ConnectorClass:
            raise ValueError(f"Unknown connector type: {connector_type}")

        return ConnectorClass(config)

    @classmethod
    def get_registered_connectors(cls) -> Dict[str, type]:
        """Get all registered connector types"""
        return dict(cls._connectors)


class ToolExecutor:
    """Executes tools using appropriate connectors"""

    def __init__(self, registry: ToolRegistry, projects_config: Dict = None):
        self.registry = registry
        self.projects_config = projects_config or {}
        self.connectors: Dict[str, BaseConnector] = {}
        self._initialize_connectors()

    def _initialize_connectors(self):
        """Initialize all configured connectors"""
        logger.info("Initializing connectors...")

        for project_name, project_config in self.registry.projects.items():
            connector_type = project_config.get("connector_type")
            connector_config = project_config.get("connector_config", {})

            key = f"{project_name}:{connector_type}"
            try:
                self.connectors[key] = ConnectorFactory.create(connector_type, connector_config)
                logger.info(f"✓ Initialized connector: {key}")
            except Exception as e:
                logger.error(f"Failed to initialize connector {key}: {e}")

    async def execute_tool(
        self, tool_id: str, parameters: Dict[str, Any]
    ) -> Dict:
        """Execute a tool with validation and error handling"""

        # Get tool definition
        tool = self.registry.get_tool(tool_id)
        if not tool:
            return {"success": False, "error": f"Tool not found: {tool_id}"}

        if not tool.enabled:
            return {"success": False, "error": f"Tool disabled: {tool_id}"}

        # Validate parameters
        validation_result = self._validate_parameters(tool, parameters)
        if not validation_result["valid"]:
            return {
                "success": False,
                "error": f"Parameter validation failed: {validation_result['errors']}",
            }

        # Get appropriate connector
        connector_key = f"{tool.project}:{tool.handler.type}"
        connector = self.connectors.get(connector_key)

        if not connector:
            return {"success": False, "error": f"No connector for tool: {tool_id}"}

        # Execute tool
        request = ConnectorRequest(
            tool_id=tool.id,
            tool_name=tool.name,
            parameters=parameters,
            handler_config=tool.handler,
        )

        response = await connector.execute(request)

        return {
            "success": response.success,
            "data": response.data,
            "error": response.error,
            "metadata": {
                "tool_id": tool_id,
                "tool_name": tool.name,
                "connector_type": tool.handler.type,
                "execution_time_ms": response.execution_time_ms,
                **(response.metadata or {}),
            },
        }

    def _validate_parameters(self, tool: ToolDefinition, parameters: Dict) -> Dict:
        """Validate tool parameters"""
        errors = []

        for param in tool.parameters:
            # Check required parameters
            if param.required and param.name not in parameters:
                errors.append(f"Missing required parameter: {param.name}")
                continue

            if param.name not in parameters:
                continue

            value = parameters[param.name]

            # Type check
            if not self._check_type(value, param.type):
                errors.append(
                    f"Invalid type for {param.name}: expected {param.type}, got {type(value).__name__}"
                )
                continue

            # Validation rules
            if param.validation:
                validation_errors = self._validate_parameter_value(
                    param.name, value, param.validation
                )
                errors.extend(validation_errors)

        return {"valid": len(errors) == 0, "errors": errors}

    def _validate_parameter_value(self, param_name: str, value: Any, validation) -> list:
        """Validate a parameter value against validation rules"""
        errors = []

        # Enum validation
        if validation.enum and value not in validation.enum:
            errors.append(
                f"Invalid value for {param_name}: {value} not in {validation.enum}"
            )

        # Min/Max validation
        if isinstance(value, (int, float)):
            if validation.min is not None and value < validation.min:
                errors.append(
                    f"Value for {param_name} is below minimum: {validation.min}"
                )
            if validation.max is not None and value > validation.max:
                errors.append(
                    f"Value for {param_name} exceeds maximum: {validation.max}"
                )

        # String length validation
        if isinstance(value, str):
            if validation.min_length and len(value) < validation.min_length:
                errors.append(
                    f"Length for {param_name} is below minimum: {validation.min_length}"
                )
            if validation.max_length and len(value) > validation.max_length:
                errors.append(
                    f"Length for {param_name} exceeds maximum: {validation.max_length}"
                )

        return errors

    def _check_type(self, value: Any, expected_type: str) -> bool:
        """Check if value matches expected type"""
        type_map = {
            "string": str,
            "integer": int,
            "number": (int, float),
            "boolean": bool,
            "array": list,
            "object": dict,
        }

        expected_class = type_map.get(expected_type)
        return isinstance(value, expected_class) if expected_class else True

    def get_connector(self, connector_key: str) -> Optional[BaseConnector]:
        """Get a specific connector"""
        return self.connectors.get(connector_key)

    async def health_check(self) -> Dict[str, Any]:
        """Check health of all connectors"""
        health_status = {"status": "ok", "connectors": {}}

        for key, connector in self.connectors.items():
            try:
                is_healthy = await connector.health_check()
                health_status["connectors"][key] = {
                    "status": "healthy" if is_healthy else "unhealthy"
                }
            except Exception as e:
                logger.error(f"Health check error for {key}: {e}")
                health_status["connectors"][key] = {"status": "error", "error": str(e)}

        return health_status
