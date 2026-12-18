"""decisions.md #76/#77: the clients, and the only code that calls a model.

Each client talks to the user through its own model and reaches the
backend only through its tools (`learning_os.tools_interface`), the same
ones agent harnesses call over MCP (`learning_os.mcp_server`):

- `chat`: the text tutoring loop (`learning-os-chat`);
- `voice/`: the voice tutoring loop (`learning-os-voice`);
- `grading`, `backfill`: the end-of-session grading pass, run by the client
  that tutored (agents grade with the tutor skill instead).

The tutoring rules come from the tutor skill (#78), via `tutor_prompt`.
No backend module imports this package.
"""
