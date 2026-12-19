"""Streamable-HTTP transport for clients on other machines (decisions.md #87).

claude.ai on the web and in the phone app reaches MCP servers from
Anthropic's cloud, so the server must be reachable over the network, and
then anyone who finds the URL could call the tools. Every request must
carry a secret token, in one of two ways:

- `Authorization: Bearer <token>`, for clients that can send a header
  (Claude Code, Claude Desktop, claude.ai where request headers exist);
- `/<token>/mcp` as the URL, for clients that can't: claude.ai's request
  headers are a beta that not every account has.

This module is transport only: the tools are the same `build_server()`
registry the stdio transport serves.
"""

import hmac
import json
from typing import Any, Awaitable, Callable

from mcp.server.transport_security import TransportSecuritySettings

from learning_os.mcp_server.server import build_server

MIN_TOKEN_LENGTH = 32
MCP_PATH = "/mcp"
LOCAL_HOSTS = ["127.0.0.1:*", "localhost:*", "[::1]:*"]
LOCAL_ORIGINS = ["http://127.0.0.1:*", "http://localhost:*", "http://[::1]:*"]

Scope = dict[str, Any]
ASGIApp = Callable[[Scope, Callable[..., Awaitable[Any]], Callable[..., Awaitable[Any]]], Awaitable[None]]


def check_token(token: str | None) -> str:
    """The token the server requires; refuses a missing or short one, so
    the HTTP transport can never start open."""
    if not token or len(token) < MIN_TOKEN_LENGTH:
        raise ValueError(
            f"MCP_TOKEN must be set to a secret of at least {MIN_TOKEN_LENGTH} characters "
            'to serve over HTTP; make one with: python -c "import secrets; print(secrets.token_urlsafe(32))"'
        )
    return token


def _same(given: str, expected: str) -> bool:
    return hmac.compare_digest(given.encode(), expected.encode())


class TokenGate:
    """ASGI middleware: lets a request through only with the token, as a
    bearer header or as the first path segment (stripped before routing).
    Plain ASGI rather than Starlette's BaseHTTPMiddleware, which would
    buffer the streamed responses; lifespan events pass straight through."""

    def __init__(self, app: ASGIApp, token: str) -> None:
        self.app = app
        self.token = check_token(token)

    async def __call__(self, scope: Scope, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        if self._has_bearer(scope):
            await self.app(scope, receive, send)
            return
        path = scope["path"]
        first, _, rest = path.lstrip("/").partition("/")
        if first and _same(first, self.token):
            inner = "/" + rest
            await self.app(dict(scope, path=inner, raw_path=inner.encode()), receive, send)
            return
        await self._refuse(send)

    def _has_bearer(self, scope: Scope) -> bool:
        for name, value in scope.get("headers", []):
            if name == b"authorization":
                scheme, _, given = value.decode("latin-1").partition(" ")
                return scheme.lower() == "bearer" and _same(given.strip(), self.token)
        return False

    @staticmethod
    async def _refuse(send: Any) -> None:
        body = json.dumps({"error": "unauthorized"}).encode()
        await send(
            {
                "type": "http.response.start",
                "status": 401,
                "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())],
            }
        )
        await send({"type": "http.response.body", "body": body})


def transport_security(public_hosts: list[str]) -> TransportSecuritySettings:
    """The SDK's DNS-rebinding check, widened to the public host names a
    tunnel forwards (it passes the public Host header through)."""
    hosts = [h.strip() for h in public_hosts if h.strip()]
    return TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=LOCAL_HOSTS + hosts + [f"{h}:*" for h in hosts],
        allowed_origins=LOCAL_ORIGINS + [f"https://{h}" for h in hosts],
    )


def build_http_app(token: str, public_hosts: list[str] | None = None, host: str = "127.0.0.1") -> ASGIApp:
    """The MCP endpoint at `/mcp`, behind the token gate. Stateless, so a
    server restart doesn't strand a client's MCP session; the tools keep
    no per-connection state (study sessions live in the ledger)."""
    app = build_server().streamable_http_app(
        streamable_http_path=MCP_PATH,
        stateless_http=True,
        transport_security=transport_security(public_hosts or []),
        host=host,
    )
    return TokenGate(app, token)


def serve(host: str, port: int, token: str | None, public_hosts: list[str]) -> None:
    import uvicorn

    app = build_http_app(check_token(token), public_hosts, host)
    # No access log: in the `/<token>/mcp` form the URL is the secret.
    uvicorn.run(app, host=host, port=port, proxy_headers=True, access_log=False, log_level="info")
