import json

import pytest
from starlette.testclient import TestClient

from learning_os.mcp_server.http import MIN_TOKEN_LENGTH, build_http_app, check_token
from learning_os.mcp_server.server import run
from learning_os.tools_interface import TOOLS

TOKEN = "t" * MIN_TOKEN_LENGTH
LOCAL = "http://localhost:8765"
ACCEPT = {"accept": "application/json, text/event-stream", "content-type": "application/json"}
INIT = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "0"}},
}


def _messages(response):
    """The JSON-RPC messages in a streamable-HTTP response (SSE or JSON)."""
    if response.headers["content-type"].startswith("application/json"):
        return [response.json()]
    return [json.loads(line[5:]) for line in response.text.splitlines() if line.startswith("data:")]


def _rpc(client, path, payload, headers=None):
    return client.post(path, json=payload, headers={**ACCEPT, **(headers or {})})


@pytest.fixture
def vault(tmp_path, monkeypatch):
    (tmp_path / "Gradient descent.md").write_text("core optimization concept\n", encoding="utf-8")
    monkeypatch.setenv("VAULT_PATH", str(tmp_path))
    return tmp_path


@pytest.mark.parametrize("token", [None, "", "short"])
def test_refuses_to_start_without_a_long_token(token):
    with pytest.raises(ValueError, match="MCP_TOKEN"):
        check_token(token)
    with pytest.raises(ValueError):
        build_http_app(token)


def test_run_http_refuses_without_token(vault, monkeypatch):
    from learning_os.config import get_settings

    monkeypatch.delenv("MCP_TOKEN", raising=False)
    monkeypatch.chdir(vault)  # no .env here
    get_settings.cache_clear()
    try:
        with pytest.raises(ValueError, match="MCP_TOKEN"):
            run(["--http"])
    finally:
        get_settings.cache_clear()


@pytest.mark.parametrize(
    "path,headers",
    [
        ("/mcp", {}),
        ("/mcp", {"authorization": "Bearer wrong"}),
        ("/mcp", {"authorization": f"Basic {TOKEN}"}),
        ("/wrong/mcp", {}),
        (f"/{TOKEN}x/mcp", {}),
        ("/", {}),
    ],
)
def test_requests_without_the_token_are_refused(vault, path, headers):
    with TestClient(build_http_app(TOKEN), base_url=LOCAL) as client:
        response = _rpc(client, path, INIT, headers)
    assert response.status_code == 401
    assert response.json() == {"error": "unauthorized"}


@pytest.mark.parametrize(
    "path,headers",
    [
        ("/mcp", {"authorization": f"Bearer {TOKEN}"}),
        (f"/{TOKEN}/mcp", {}),
    ],
)
def test_initialize_with_the_token_in_header_or_path(vault, path, headers):
    with TestClient(build_http_app(TOKEN), base_url=LOCAL) as client:
        response = _rpc(client, path, INIT, headers)
    assert response.status_code == 200
    (message,) = _messages(response)
    assert message["result"]["serverInfo"]["name"] == "learning-os"


def test_list_and_call_a_tool_over_http(vault):
    with TestClient(build_http_app(TOKEN), base_url=LOCAL) as client:
        path = f"/{TOKEN}/mcp"
        listed = _messages(_rpc(client, path, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}))[0]
        called = _messages(
            _rpc(
                client,
                path,
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "search_notes", "arguments": {"query": "gradient descent"}},
                },
            )
        )[0]
    assert {tool["name"] for tool in listed["result"]["tools"]} == set(TOOLS)
    assert called["result"].get("isError") is not True
    assert "Gradient descent" in called["result"]["content"][0]["text"]


def test_unknown_host_is_refused_and_public_host_allowed(vault):
    bearer = {"authorization": f"Bearer {TOKEN}"}
    with TestClient(build_http_app(TOKEN, ["box.example.net"]), base_url="https://evil.example") as client:
        assert _rpc(client, "/mcp", INIT, bearer).status_code == 421
    with TestClient(build_http_app(TOKEN, ["box.example.net"]), base_url="https://box.example.net") as client:
        assert _rpc(client, "/mcp", INIT, bearer).status_code == 200
