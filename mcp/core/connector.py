# mcp/core/connector.py
"""Base connector interface for tool execution"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class BaseConnector(ABC):
    """Base class for all connectors"""

    connector_type: str = "base"

    @abstractmethod
    async def execute(self, request: "ConnectorRequest") -> "ConnectorResponse":
        """Execute tool request - must be implemented by subclasses"""
        pass

    @abstractmethod
    def validate_config(self, config: Dict) -> bool:
        """Validate connector configuration - must be implemented by subclasses"""
        pass

    async def health_check(self) -> bool:
        """Check if connector is healthy"""
        return True
