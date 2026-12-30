# Changelog

## [0.2.0] - 2026-12-30

Context tools now choose between a global and a per-session mode with `context_mode`, which replaces `as_user_message`. Local context tools need Brawler 0.28.0 or later.

**Breaking changes / migration:**

* Replaced `context_tool(as_user_message=...)` with `context_tool(context_mode='global' | 'local')`. Remove `as_user_message=False` (`'global'` is the default) and change `as_user_message=True` to `context_mode='local'`. Any other value raises `ValueError`.
* Context tools stamp `_meta.mcp_server.context_mode` instead of `_meta.mcp_server.as_user_message`. Clients that read the old key must read the new one. Brawler reads `context_mode` from 0.28.0; earlier versions ignore it and treat every context tool as global.
* A `'local'` tool is called once per session with that session's input, and its result becomes a user message of that session only. A `'global'` tool is called once per request, and its result is appended to the system prompt.
* Renamed the example package in the wheel from `examples` to `brawler_mcp_server_examples`, so it no longer installs a generic top-level `examples` module. The `brawler-mcp-example` and `brawler-mcp-task-server` commands keep their names.

**Core library:**

* Exported `tool_task` from the package root, to resolve the agent task of a FastMCP or MCP SDK tool object.
* Exported the `ContextMode` type from `brawler_mcp_server.tasks`.
* Added typed overloads to `BrawlerMCP.tool`, so type checkers keep the signature of the decorated function.

**Fixes:**

* `@eval_tool` and the example servers now work on Python 3.10 and 3.11, where registering an evaluation tool raised `PydanticUserError`. This adds `typing-extensions` as a direct dependency.
* A tool with several task tags and no `_meta.mcp_server.task` now always resolves to the same task (the first match in `AgentTask` order).
* `@eval_tool` now rejects a feedback annotation that is not `str`, `None` or a union of the two, such as `dict[str, None]`.

**Examples and docs:**

* Removed the training-tagged tool from the example task server.
* Documented the public exports, the `testkit` helpers and the accepted evaluation return types in the README.
