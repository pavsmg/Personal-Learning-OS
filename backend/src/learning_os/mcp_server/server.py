import inspect
from typing import Any, Callable

from mcp.server import MCPServer

from learning_os.tools_interface import TOOLS, call_tool


def _public_wrapper(name: str, handler: Callable[..., Any]) -> Callable[..., Any]:
    """MCP's introspection rejects leading-underscore parameters outright
    (e.g. sessions/service.py's `finish_session(_log=...)`, an internal hook,
    not part of the public contract — tools_interface/registry.py already
    excludes these from our own JSON-schema generation the same way).
    Wraps the handler with a signature that strips them, so MCP sees the
    same public parameter set our own registry already computes, without
    needing per-tool special-casing."""

    original_signature = inspect.signature(handler, eval_str=True)
    public_parameters = [p for p in original_signature.parameters.values() if not p.name.startswith("_")]

    def wrapper(**kwargs: Any) -> Any:
        return call_tool(name, **kwargs)

    wrapper.__signature__ = original_signature.replace(parameters=public_parameters)  # type: ignore[attr-defined]
    wrapper.__name__ = name
    wrapper.__doc__ = handler.__doc__
    return wrapper


def build_server() -> MCPServer:
    server = MCPServer(name="learning-os", description="Personal Learning OS backend tools.")
    for name, tool in TOOLS.items():
        server.add_tool(_public_wrapper(name, tool.handler), name=name, description=tool.description)
    return server


def run(argv: list[str] | None = None) -> None:
    """`learning-os-mcp` serves stdio, for a harness on this machine;
    `learning-os-mcp --http` serves the network, behind a token
    (decisions.md #87; settings MCP_TOKEN, MCP_HOST, MCP_PORT,
    MCP_PUBLIC_HOSTS)."""
    import argparse

    parser = argparse.ArgumentParser(prog="learning-os-mcp", description="Personal Learning OS MCP server.")
    parser.add_argument("--http", action="store_true", help="serve streamable HTTP instead of stdio")
    args = parser.parse_args(argv)
    if not args.http:
        build_server().run(transport="stdio")
        return

    from learning_os.config import get_settings
    from learning_os.mcp_server.http import serve

    settings = get_settings()
    serve(settings.mcp_host, settings.mcp_port, settings.mcp_token, settings.mcp_public_hosts.split(","))


if __name__ == "__main__":
    run()
