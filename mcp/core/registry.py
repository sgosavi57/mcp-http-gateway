# mcp/core/registry.py
"""Tool registry with configuration-driven management"""

from typing import Dict, List, Optional, Any
from pathlib import Path
import yaml
import logging
from mcp.core.types import (
    ToolDefinition,
    ToolParameter,
    HandlerConfig,
    ParameterValidation,
    ToolUsageExample,
    ToolDependency,
)

logger = logging.getLogger(__name__)


class ToolRegistry:
    """Central registry for managing tools from multiple projects"""

    def __init__(self, config_dir: Path = None):
        self.config_dir = config_dir or Path("mcp/config")
        self.tools: Dict[str, ToolDefinition] = {}
        self.projects: Dict[str, Dict] = {}
        self.aliases: Dict[str, str] = {}
        self.categories: Dict[str, List[str]] = {}
        self.logger = logger

    def load_configuration(self):
        """Load all tool and project configurations"""
        self.logger.info(f"Loading MCP configurations from {self.config_dir}")

        try:
            # Load master config
            master_config_path = self.config_dir / "tools.yaml"
            if not master_config_path.exists():
                self.logger.warning(f"Master config not found: {master_config_path}")
                return

            master_config = self._load_yaml(master_config_path)

            # Load projects
            if "projects" in master_config:
                for project_config in master_config["projects"]:
                    if project_config.get("enabled", True):
                        self._load_project(project_config)

            # Load global tools
            if "tools" in master_config:
                for tool_config in master_config["tools"]:
                    self._register_tool(tool_config)

            # Load aliases
            if "aliases" in master_config:
                self.aliases = master_config["aliases"]

            # Build category index
            self._build_category_index()

            self.logger.info(
                f"✓ Loaded {len(self.tools)} tools from {len(self.projects)} projects"
            )

        except Exception as e:
            self.logger.error(f"Error loading configuration: {e}", exc_info=True)

    def _load_project(self, project_config: Dict):
        """Load tools from a specific project"""
        project_name = project_config["name"]
        config_file = project_config["config_file"]

        try:
            # Resolve path relative to the mcp-http-gateway root, not mcp/config
            project_config_path = self.config_dir.parent.parent / config_file
            
            if not project_config_path.exists():
                self.logger.warning(f"Project config not found: {project_config_path}")
                return

            project_tools_config = self._load_yaml(project_config_path)

            self.projects[project_name] = project_config

            # Load tools from project
            for tool_config in project_tools_config.get("tools", []):
                tool_config["project"] = project_name
                self._register_tool(tool_config)

            self.logger.info(f"✓ Loaded project: {project_name}")

        except Exception as e:
            self.logger.error(f"Error loading project {project_name}: {e}")

    def _register_tool(self, tool_config: Dict):
        """Register a single tool with enhanced context"""
        tool_id = tool_config.get("id")

        # Validate tool config
        if not self._validate_tool_config(tool_config):
            self.logger.error(f"Invalid tool config: {tool_id}")
            return

        # Skip disabled tools
        if not tool_config.get("enabled", True):
            self.logger.debug(f"Skipping disabled tool: {tool_id}")
            return

        try:
            # Parse parameters with enhanced context
            parameters = []
            for param_config in tool_config.get("parameters", []):
                validation = None
                if "validation" in param_config:
                    validation = ParameterValidation(**param_config["validation"])

                param = ToolParameter(
                    name=param_config.get("name"),
                    type=param_config.get("type"),
                    description=param_config.get("description"),
                    required=param_config.get("required", False),
                    default=param_config.get("default"),
                    validation=validation,
                    examples=param_config.get("examples"),
                    help_text=param_config.get("help_text"),
                    related_fields=param_config.get("related_fields"),
                    depends_on=param_config.get("depends_on"),
                )
                parameters.append(param)

            # Parse handler config
            handler_config = tool_config.get("handler", {})
            handler = HandlerConfig(
                type=handler_config.get("type", "http"),
                method=handler_config.get("method"),
                path=handler_config.get("path"),
                module=handler_config.get("module"),
                class_name=handler_config.get("class"),
                function=handler_config.get("function"),
                service_url=handler_config.get("service_url"),
                path_params=handler_config.get("path_params"),
                query_params=handler_config.get("query_params"),
                body_params=handler_config.get("body_params"),
                headers=handler_config.get("headers"),
                response_field=handler_config.get("response_field"),
                transform=handler_config.get("transform"),
            )

            # Parse examples with business context
            examples = []
            for ex_config in tool_config.get("examples", []):
                example = ToolUsageExample(
                    description=ex_config.get("description"),
                    parameters=ex_config.get("parameters", {}),
                    expected_output_description=ex_config.get("expected_output_description", ""),
                    use_case=ex_config.get("use_case", ""),
                    business_value=ex_config.get("business_value", ""),
                )
                examples.append(example)

            # Parse dependencies
            dependencies = []
            for dep_config in tool_config.get("dependencies", []):
                dependency = ToolDependency(
                    name=dep_config.get("name"),
                    type=dep_config.get("type"),
                    required=dep_config.get("required", True),
                    description=dep_config.get("description"),
                    fallback_available=dep_config.get("fallback_available", False),
                )
                dependencies.append(dependency)

            # Create tool definition
            tool = ToolDefinition(
                id=tool_id,
                name=tool_config.get("name"),
                description=tool_config.get("description"),
                long_description=tool_config.get("long_description", ""),
                category=tool_config.get("category", "custom"),
                enabled=tool_config.get("enabled", True),
                version=tool_config.get("version", "1.0.0"),
                parameters=parameters,
                handler=handler,
                use_cases=tool_config.get("use_cases", []),
                examples=examples,
                related_tools=tool_config.get("related_tools", []),
                dependencies=dependencies,
                output_description=tool_config.get("output_description", ""),
                output_schema=tool_config.get("output_schema"),
                tags=tool_config.get("tags", []),
                permissions=tool_config.get("permissions"),
                rate_limit=tool_config.get("rate_limit"),
                cache_ttl=tool_config.get("cache_ttl"),
                timeout=tool_config.get("timeout", 30),
                project=tool_config.get("project"),
                owner=tool_config.get("owner"),
                created_at=tool_config.get("created_at"),
                updated_at=tool_config.get("updated_at"),
            )

            self.tools[tool_id] = tool
            self.logger.debug(f"✓ Registered tool: {tool_id}")

        except Exception as e:
            self.logger.error(f"Error registering tool {tool_id}: {e}")

    def _validate_tool_config(self, config: Dict) -> bool:
        """Validate tool configuration"""
        required_fields = ["id", "name", "description", "handler"]
        return all(field in config for field in required_fields)

    def _load_yaml(self, path: Path) -> Dict:
        """Load YAML configuration file"""
        with open(path, "r") as f:
            return yaml.safe_load(f) or {}

    def _build_category_index(self):
        """Build index of tools by category"""
        self.categories.clear()
        for tool in self.tools.values():
            if tool.category not in self.categories:
                self.categories[tool.category] = []
            self.categories[tool.category].append(tool.id)

    def get_tool(self, tool_id: str) -> Optional[ToolDefinition]:
        """Get tool by ID or alias"""
        resolved_id = self.aliases.get(tool_id, tool_id)
        return self.tools.get(resolved_id)

    def list_tools(
        self,
        project: Optional[str] = None,
        category: Optional[str] = None,
        enabled_only: bool = True,
    ) -> List[ToolDefinition]:
        """List tools with optional filtering"""
        tools = list(self.tools.values())

        if enabled_only:
            tools = [t for t in tools if t.enabled]

        if project:
            tools = [t for t in tools if t.project == project]

        if category:
            tools = [t for t in tools if t.category == category]

        return tools

    def get_tools_by_tag(self, tag: str) -> List[ToolDefinition]:
        """Get tools by tag"""
        return [t for t in self.tools.values() if tag in t.tags]

    def get_tools_by_category(self, category: str) -> List[ToolDefinition]:
        """Get all tools in a category"""
        return self.list_tools(category=category)

    def get_related_tools(self, tool_id: str) -> List[ToolDefinition]:
        """Get tools related to a specific tool"""
        tool = self.get_tool(tool_id)
        if not tool:
            return []
        return [self.get_tool(rid) for rid in tool.related_tools if self.get_tool(rid)]

    def get_tool_schema(self, tool_id: str) -> Dict:
        """Get tool schema for MCP"""
        tool = self.get_tool(tool_id)
        if not tool:
            return None
        return tool.to_mcp_tool_schema()

    def get_tool_llm_context(self, tool_id: str) -> Dict:
        """Get rich context for LLM understanding"""
        tool = self.get_tool(tool_id)
        if not tool:
            return None
        return tool.to_llm_context()

    def get_all_tools_llm_context(self) -> Dict[str, Any]:
        """Get context for all available tools"""
        return {
            "tools": [
                self.get_tool_llm_context(tool.id)
                for tool in self.list_tools(enabled_only=True)
            ],
            "categories": list(self.categories.keys()),
            "projects": list(self.projects.keys()),
            "total_tools": len(self.tools),
            "enabled_tools": len([t for t in self.tools.values() if t.enabled]),
        }

    def reload(self):
        """Reload all configurations"""
        self.tools.clear()
        self.projects.clear()
        self.aliases.clear()
        self.categories.clear()
        self.load_configuration()
        self.logger.info("Tool registry reloaded")
