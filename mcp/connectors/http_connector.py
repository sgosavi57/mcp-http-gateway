# mcp/connectors/http_connector.py
"""HTTP-based connector for calling REST APIs"""

import httpx
import logging
import time
from typing import Dict, Any
from mcp.core.connector import BaseConnector
from mcp.core.types import ConnectorRequest, ConnectorResponse

logger = logging.getLogger(__name__)


class HTTPConnector(BaseConnector):
    """HTTP connector for REST API calls"""

    connector_type = "http"

    def __init__(self, config: Dict):
        self.config = config
        self.base_url = config.get("base_url")
        self.timeout = config.get("timeout", 30)
        self.headers = config.get("headers", {})
        self.auth_type = config.get("auth_type")
        self.auth_config = config.get("auth_config", {})
        self.retry_attempts = config.get("retry_attempts", 3)

        if not self.validate_config(config):
            raise ValueError("Invalid HTTP connector configuration")

        logger.info(f"Initialized HTTP connector: {self.base_url}")

    async def execute(self, request: ConnectorRequest) -> ConnectorResponse:
        """Execute HTTP request"""
        start_time = time.time()

        try:
            handler = request.handler_config
            method = (handler.method or "GET").upper()
            path = handler.path or ""

            # Build URL
            url = self._build_url(path, handler, request.parameters)

            # Build headers
            headers = self._build_headers()

            # Build body (for POST/PUT)
            body = None
            if method in ["POST", "PUT", "PATCH"]:
                body = self._build_body(handler, request.parameters)

            logger.debug(f"HTTP {method} {url}")

            # Execute request with retries
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.request(
                    method=method, url=url, headers=headers, json=body
                )

                response.raise_for_status()
                data = response.json()

                execution_time = (time.time() - start_time) * 1000

                return ConnectorResponse(
                    success=True,
                    data=data,
                    execution_time_ms=execution_time,
                    metadata={"status_code": response.status_code, "url": url},
                )

        except httpx.HTTPError as e:
            logger.error(f"HTTP error: {e}")
            execution_time = (time.time() - start_time) * 1000
            return ConnectorResponse(
                success=False,
                error=f"HTTP error: {str(e)}",
                execution_time_ms=execution_time,
            )
        except Exception as e:
            logger.error(f"Connector error: {e}")
            execution_time = (time.time() - start_time) * 1000
            return ConnectorResponse(
                success=False,
                error=f"Connector error: {str(e)}",
                execution_time_ms=execution_time,
            )

    def _build_url(self, path: str, handler, params: Dict) -> str:
        """Build complete URL with path parameters"""
        url = f"{self.base_url}{path}"

        # Replace path parameters
        if handler.path_params:
            for path_key, param_key in handler.path_params.items():
                value = params.get(param_key)
                if value:
                    url = url.replace(f"{{{path_key}}}", str(value))

        # Add query parameters
        if handler.query_params:
            query_parts = []
            for query_key, param_key in handler.query_params.items():
                value = params.get(param_key)
                if value is not None:
                    query_parts.append(f"{query_key}={value}")

            if query_parts:
                url += "?" + "&".join(query_parts)

        return url

    def _build_headers(self) -> Dict:
        """Build request headers with authentication"""
        headers = dict(self.headers)

        if self.auth_type == "bearer":
            token = self.auth_config.get("token")
            if token:
                headers["Authorization"] = f"Bearer {token}"

        return headers

    def _build_body(self, handler, params: Dict) -> Dict:
        """Build request body for POST/PUT"""
        if handler.body_params:
            body = {}
            for body_key, param_key in handler.body_params.items():
                value = params.get(param_key)
                if value is not None:
                    body[body_key] = value
            return body
        return params

    def validate_config(self, config: Dict) -> bool:
        """Validate HTTP connector config"""
        return "base_url" in config

    async def health_check(self) -> bool:
        """Check if API is accessible"""
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(f"{self.base_url}/health")
                return response.status_code == 200
        except Exception as e:
            logger.warning(f"Health check failed: {e}")
            return False
