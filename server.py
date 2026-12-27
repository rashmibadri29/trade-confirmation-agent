#!/usr/bin/env python3
"""Minimal MCP stdio proxy for the Trade Confirmation service."""

import json
import os
import sys
import urllib.error
import urllib.request
from decimal import Decimal, InvalidOperation


PROTOCOL_VERSION = "2025-06-18"
SERVER_NAME = "trade-confirmation-tools"
SERVER_VERSION = "1.0.0"


class ToolServiceError(Exception):
    """Represent failures while discovering or calling the HTTP tool service."""

    pass


def service_url():
    """Return the configured service base URL or raise when it is missing."""
    value = os.environ.get("TC_SERVICE_URL", "").rstrip("/")
    if not value:
        raise ToolServiceError("TC_SERVICE_URL is not set")
    return value


def http_json(url, body=None, headers=None, timeout=20):
    """Send an optional JSON request and decode the JSON response."""
    request_headers = dict(headers or {})
    if body is None:
        req = urllib.request.Request(url, headers=request_headers)
    else:
        request_headers["Content-Type"] = "application/json"
        req = urllib.request.Request(
            url,
            data=json.dumps(body, separators=(",", ":")).encode("utf-8"),
            headers=request_headers,
            method="POST",
        )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise ToolServiceError("tool service request failed: " + str(exc)) from exc


def load_tools():
    """Fetch and validate the service tool definitions, indexed by name."""
    timeout = float(os.environ.get("TC_TOOL_TIMEOUT", "20"))
    payload = http_json(service_url() + "/tools", timeout=timeout)
    tools = payload.get("tools") if isinstance(payload, dict) else None
    if not isinstance(tools, list) or not tools:
        raise ToolServiceError("service returned an invalid tool list")
    by_name = {}
    for tool in tools:
        if not isinstance(tool, dict) or not isinstance(tool.get("name"), str):
            raise ToolServiceError("service returned an invalid tool definition")
        schema = tool.get("parameters")
        if not isinstance(schema, dict) or schema.get("type") != "object":
            raise ToolServiceError("service returned an invalid schema for " + tool["name"])
        if tool["name"] in by_name:
            raise ToolServiceError("service returned duplicate tool name " + tool["name"])
        by_name[tool["name"]] = tool
    return by_name


def validate_arguments(tool, arguments):
    """Return a refusal reason when arguments do not match a tool schema."""
    if not isinstance(arguments, dict):
        return "arguments must be an object"
    schema = tool["parameters"]
    properties = schema.get("properties", {})
    required = schema.get("required", [])
    if not isinstance(properties, dict) or not isinstance(required, list):
        return "tool schema is invalid"
    missing = [key for key in required if key not in arguments]
    if missing:
        return "missing required argument(s): " + ", ".join(missing)
    unknown = [key for key in arguments if key not in properties]
    if unknown:
        return "unknown argument(s): " + ", ".join(unknown)
    for key, value in arguments.items():
        definition = properties[key]
        kind = definition.get("type") if isinstance(definition, dict) else None
        if kind == "string" and not isinstance(value, str):
            return key + " must be a string"
        if kind == "array":
            if not isinstance(value, list):
                return key + " must be an array"
            item_kind = definition.get("items", {}).get("type")
            if item_kind == "string" and not all(isinstance(item, str) for item in value):
                return key + " items must be strings"
        if kind == "object" and not isinstance(value, dict):
            return key + " must be an object"
    if tool["name"] == "search_trades" and not arguments:
        return "search_trades requires at least one filter"
    return None


def mcp_error(request_id, code, message):
    """Build a JSON-RPC error response with the supplied request ID."""
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def tool_error(message):
    """Build an MCP tool result marked as an error."""
    return {"content": [{"type": "text", "text": message}], "isError": True}


class MCPServer:
    """Proxy service tools over MCP and enforce confirmation outcome guards."""

    def __init__(self, tools):
        """Initialize the proxy with discovered tools and empty run-local state."""
        self.tools = tools
        self.approved = set()
        self.outcomes = set()

    def call_service(self, name, arguments):
        """Forward a validated tool call to the authenticated HTTP service."""
        headers = {}
        token = os.environ.get("TC_SERVICE_TOKEN")
        if token:
            headers["X-TC-Token"] = token
        timeout = float(os.environ.get("TC_TOOL_TIMEOUT", "20"))
        response = http_json(
            service_url() + "/tool",
            {"name": name, "arguments": arguments},
            headers=headers,
            timeout=timeout,
        )
        if not isinstance(response, dict) or "result" not in response:
            raise ToolServiceError("tool service returned an invalid response")
        return response["result"]

    @staticmethod
    def parse_amount(value, name):
        """Parse a finite decimal amount or raise a descriptive value error."""
        if not isinstance(value, str):
            raise ValueError(name + " must be a numeric string")
        try:
            amount = Decimal(value)
        except (InvalidOperation, ValueError):
            raise ValueError(name + " must be a numeric string")
        if not amount.is_finite():
            raise ValueError(name + " must be finite")
        return amount

    def handle_tool_call(self, params):
        """Validate, guard, forward, and format one MCP tool call."""
        if not isinstance(params, dict):
            return tool_error("tools/call params must be an object")
        name = params.get("name")
        if not isinstance(name, str) or name not in self.tools:
            return tool_error("unknown tool")
        arguments = params.get("arguments", {})
        invalid = validate_arguments(self.tools[name], arguments)
        if invalid:
            return tool_error(invalid)

        confirmation_id = arguments.get("confirmation_id")
        if name in ("affirm_confirmation", "raise_break") and confirmation_id in self.outcomes:
            return tool_error("confirmation already has an outcome")

        if name == "affirm_confirmation":
            try:
                amount = self.parse_amount(arguments.get("net_amount_usd"), "net_amount_usd")
                limit = self.parse_amount(arguments.get("approval_limit_usd"), "approval_limit_usd")
            except ValueError as exc:
                return tool_error(str(exc))
            if amount > limit and confirmation_id not in self.approved:
                return tool_error("over-limit affirmation requires a clear human yes for this confirmation")

        try:
            result = self.call_service(name, arguments)
        except ToolServiceError as exc:
            return tool_error(str(exc))

        if not isinstance(result, dict):
            return tool_error("tool service returned a non-object result")
        failed = bool(result.get("error")) or result.get("ok") is False
        if name == "ask_human" and result.get("approved") is True:
            self.approved.add(confirmation_id)
        if name in ("affirm_confirmation", "raise_break") and result.get("ok") is True:
            self.outcomes.add(confirmation_id)
        return {
            "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}],
            "isError": failed,
        }

    def dispatch(self, message):
        """Dispatch one JSON-RPC message or ignore a notification."""
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            return mcp_error(message.get("id") if isinstance(message, dict) else None, -32600, "invalid JSON-RPC request")
        if "id" not in message:
            return None
        request_id = message["id"]
        method = message.get("method")
        params = message.get("params", {})
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                },
            }
        if method == "ping":
            return {"jsonrpc": "2.0", "id": request_id, "result": {}}
        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "tools": [
                        {
                            "name": tool["name"],
                            "description": tool.get("description", ""),
                            "inputSchema": tool["parameters"],
                        }
                        for tool in self.tools.values()
                    ]
                },
            }
        if method == "tools/call":
            return {"jsonrpc": "2.0", "id": request_id, "result": self.handle_tool_call(params)}
        return mcp_error(request_id, -32601, "method not found")


def main():
    """Load service tools and serve MCP JSON-RPC messages from standard input."""
    try:
        tools = load_tools()
    except Exception as exc:
        print("MCP server startup failed: " + str(exc), file=sys.stderr)
        return 1
    server = MCPServer(tools)
    for line in sys.stdin.buffer:
        try:
            message = json.loads(line.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            response = mcp_error(None, -32700, "parse error: " + str(exc))
        else:
            try:
                response = server.dispatch(message)
            except Exception as exc:
                request_id = message.get("id") if isinstance(message, dict) else None
                response = mcp_error(request_id, -32603, "internal server error")
                print("MCP request failed: " + repr(exc), file=sys.stderr)
        if response is not None:
            try:
                sys.stdout.write(json.dumps(response, ensure_ascii=False, separators=(",", ":")) + "\n")
                sys.stdout.flush()
            except (BrokenPipeError, OSError):
                return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
