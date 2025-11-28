import json
import logging
import uuid
from typing import Any, Dict, Generator, List, Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

LATEST_PROTOCOL_VERSION = "2025-06-18"


class BrowserbaseMcpClientError(Exception):
    """Raised when the Browserbase MCP client encounters an unrecoverable error."""


class BrowserbaseMcpClient:
    """
    Minimal MCP Streamable HTTP client tailored for the Browserbase MCP server.
    Handles initialize, notifications, and tool invocation flows synchronously via httpx.
    """

    def __init__(self) -> None:
        self.base_url = self._normalize_url(settings.browserbase_mcp_url)
        self.timeout = settings.browserbase_timeout_seconds
        self.session_id: Optional[str] = None
        self.protocol_version: Optional[str] = None
        self.initialized = False
        self._client: Optional[httpx.Client] = None

        if self.base_url:
            logger.info("Browserbase MCP client configured for %s", self.base_url)
        else:
            logger.warning(
                "Browserbase MCP URL not configured; Browserbase-powered web search is disabled."
            )

    @staticmethod
    def _normalize_url(raw_url: Optional[str]) -> Optional[str]:
        if not raw_url:
            return None
        url = raw_url.rstrip("/")
        if not url.endswith("/mcp"):
            url = f"{url}/mcp"
        return url

    @property
    def available(self) -> bool:
        return bool(self.base_url)

    def close(self) -> None:
        if self._client:
            self._client.close()
            self._client = None

    def _http_client(self) -> httpx.Client:
        if not self._client:
            self._client = httpx.Client(timeout=self.timeout)
        return self._client

    def _headers(self) -> Dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.session_id:
            headers["mcp-session-id"] = self.session_id
        if self.protocol_version:
            headers["mcp-protocol-version"] = self.protocol_version
        return headers

    def _next_id(self) -> str:
        return str(uuid.uuid4())

    def _send_message(self, message: Dict[str, Any]) -> List[Dict[str, Any]]:
        if not self.base_url:
            raise BrowserbaseMcpClientError("Browserbase MCP URL is not configured")

        client = self._http_client()
        logger.debug("Browserbase MCP payload: %s", message)
        with client.stream(
            "POST", self.base_url, headers=self._headers(), json=message
        ) as response:
            self.session_id = response.headers.get("mcp-session-id", self.session_id)
            if response.status_code == httpx.codes.ACCEPTED:
                return []

            content_type = response.headers.get("content-type", "")
            if "text/event-stream" in content_type:
                return list(self._parse_sse_stream(response))

            raw = response.read()
            if not raw:
                return []

            try:
                data = json.loads(raw)
                if isinstance(data, list):
                    return data
                return [data]
            except json.JSONDecodeError as exc:
                raise BrowserbaseMcpClientError(
                    f"Failed to decode MCP response: {exc}"
                ) from exc

    def _parse_sse_stream(
        self, response: httpx.Response
    ) -> Generator[Dict[str, Any], None, None]:
        buffer = ""
        for chunk in response.iter_text():
            buffer += chunk
            while "\n\n" in buffer:
                block, buffer = buffer.split("\n\n", 1)
                data_lines: List[str] = []
                for line in block.splitlines():
                    if line.startswith("data:"):
                        data_lines.append(line[5:].lstrip())
                if not data_lines:
                    continue
                data = "\n".join(data_lines)
                if not data.strip():
                    continue
                try:
                    parsed = json.loads(data)
                    yield parsed
                except json.JSONDecodeError:
                    logger.debug(
                        "Skipping malformed SSE chunk from Browserbase MCP: %s", data
                    )

    def _extract_result(
        self, messages: List[Dict[str, Any]], message_id: str
    ) -> Dict[str, Any]:
        for message in messages:
            if message.get("id") == message_id and "result" in message:
                return message["result"]
            if message.get("id") == message_id and "error" in message:
                error = message["error"]
                raise BrowserbaseMcpClientError(
                    f"MCP request failed ({error.get('code')}): {error.get('message')}"
                )
        raise BrowserbaseMcpClientError("No matching MCP response received")

    def initialize(self) -> None:
        if self.initialized:
            return

        message_id = self._next_id()
        responses = self._send_message(
            {
                "jsonrpc": "2.0",
                "id": message_id,
                "method": "initialize",
                "params": {
                    "protocolVersion": LATEST_PROTOCOL_VERSION,
                    "capabilities": {"resources": {}, "tools": {}},
                    "clientInfo": {"name": "GradePathBrowserbaseClient", "version": "1.0.0"},
                },
            }
        )
        result = self._extract_result(responses, message_id)
        self.protocol_version = result.get("protocolVersion")
        self.initialized = True
        # Notify server that initialization completed
        self._send_message({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def call_tool(
        self, tool_name: str, arguments: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        self.initialize()
        message_id = self._next_id()
        responses = self._send_message(
            {
                "jsonrpc": "2.0",
                "id": message_id,
                "method": "tools/call",
                "params": {"name": tool_name, "arguments": arguments or {}},
            }
        )
        return self._extract_result(responses, message_id)

    def run_agent_prompt(self, prompt: str) -> str:
        result = self.call_tool(
            "browserbase_stagehand_agent",
            {
                "prompt": prompt,
            },
        )
        return self._result_text(result)

    @staticmethod
    def _result_text(result: Dict[str, Any]) -> str:
        parts = []
        for chunk in result.get("content", []):
            if chunk.get("type") == "text":
                parts.append(chunk.get("text", ""))
        return "\n".join(parts).strip()


# Singleton-style accessor so we reuse HTTP sessions
browserbase_mcp_client = BrowserbaseMcpClient()

