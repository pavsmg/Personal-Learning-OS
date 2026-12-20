import asyncio
import pytest

from mcp.client._memory import InMemoryTransport
from mcp.client.session import ClientSession

from learning_os.mcp_server import build_server
from learning_os.tools_interface import TOOLS


def test_build_server_registers_every_tool():
    server = build_server()

    registered = server._tool_manager.list_tools()

    assert {tool.name for tool in registered} == set(TOOLS.keys())
    for tool in registered:
        assert tool.description == TOOLS[tool.name].description


async def _list_and_call(server, tool_name, arguments):
    transport = InMemoryTransport(server)
    async with transport as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            listed = await session.list_tools()
            result = await session.call_tool(tool_name, arguments)
            return listed, result


def test_real_protocol_call_through_dispatches_to_search_notes(tmp_path, monkeypatch):
    (tmp_path / "Gradient descent.md").write_text("core optimization concept\n", encoding="utf-8")
    monkeypatch.setenv("VAULT_PATH", str(tmp_path))

    server = build_server()
    listed, result = asyncio.run(_list_and_call(server, "search_notes", {"query": "gradient descent"}))

    assert len(listed.tools) == len(TOOLS)
    assert result.is_error is not True
    assert "Gradient descent" in result.content[0].text


def test_real_protocol_call_through_surfaces_a_tool_error(tmp_path, monkeypatch):
    monkeypatch.setenv("VAULT_PATH", str(tmp_path))
    server = build_server()

    _, result = asyncio.run(_list_and_call(server, "create_session", {"topic": "nothing here"}))

    assert result.is_error is True
    assert "No vault notes found" in result.content[0].text


async def _call_many(server, calls):
    transport = InMemoryTransport(server)
    async with transport as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            return [await session.call_tool(tool, arguments) for tool, arguments in calls]


def test_tools_with_their_own_name_parameter_dispatch(tmp_path, monkeypatch):
    """record_pattern, update_pattern and check_pattern take `name`, which once
    collided with call_tool's own first argument ("got multiple values for
    argument 'name'"), so every such call failed over MCP."""
    monkeypatch.setenv("VAULT_PATH", str(tmp_path))
    pattern = {"area": "english", "name": "crush vs crash"}

    recorded, updated, checked, listed = asyncio.run(
        _call_many(
            build_server(),
            [
                ("record_pattern", {**pattern, "example": "Said crush for crash", "kind": "knowledge"}),
                ("update_pattern", {**pattern, "diagnosis": "confuses the two vowels"}),
                ("check_pattern", {**pattern, "note": "said crash in a sentence"}),
                ("list_patterns", {"area": "english"}),
            ],
        )
    )

    for result in (recorded, updated, checked, listed):
        assert result.is_error is not True, result.content[0].text
    assert "crush vs crash" in listed.content[0].text
    assert "watching" in listed.content[0].text
    assert "confuses the two vowels" in listed.content[0].text


def test_call_tool_takes_a_name_argument_for_the_tool():
    from learning_os.tools_interface import call_tool

    params = {
        tool_name
        for tool_name, tool in TOOLS.items()
        if "name" in tool.parameters_schema.get("properties", {})
    }
    assert {"record_pattern", "update_pattern", "check_pattern"} <= params
    with pytest.raises(ValueError):  # reaches the tool (unknown pattern), not a TypeError
        call_tool("update_pattern", area="nowhere", name="nothing", kind="habit")
