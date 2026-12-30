# Brawler MCP Server (Python)

FastMCP wrapper that tags tools with **agent tasks** so a client can list and run context, completion, evaluation, post, and none tools from one MCP server.

This is not a fork of [FastMCP](https://github.com/PrefectHQ/fastmcp). It depends on FastMCP 4 and subclasses `FastMCP`. Later language ports (`brawler-mcp-server-typescript`, and so on) should implement the same wire contract.

Brawler agents attach one MCP server as a resource, then fetch tools by task: context tools build the prompt, completion tools are offered to the model, post and eval tools run after a result. Native Brawler skills stay on the agent; MCP does not offer a skill task.

See [ROADMAP.md](ROADMAP.md).

---

## What this adds on top of FastMCP

| FastMCP | This package |
| --- | --- |
| `@mcp.tool` | Same decorator, stamped as **completion** |
| No task model | `@context_tool`, `@eval_tool`, `@post_tool`, `@none_tool` |
| Tags are optional | Every task decorator sets a task tag and `_meta.mcp_server` |
| `tools/list` returns a flat list | Clients filter by `_meta.mcp_server.task` (or call `tools_by_task`) |

Untagged tools from a plain FastMCP server are treated as **completion** by Brawler. Tools from this package always carry an explicit task. FastMCP tags that are not agent tasks (for example `skill`, `router`) are ignored when resolving the task; an unknown ``mcp_server.task`` value is treated as **none**.

---

## Install

```bash
uv add brawler-mcp-server-python
# or
pip install brawler-mcp-server-python
```

Requires Python 3.10+ and FastMCP 4.1.1+ (`>=4.1.1,<5`).

---

## Quick start

```python
from brawler_mcp_server import BrawlerMCP

mcp = BrawlerMCP('Docs')


@mcp.context_tool
def policies() -> str:
    """Injected into the agent system prompt."""
    return 'Always cite sources.'


@mcp.context_tool(context_mode='local')
def ticket(ticket_id: str) -> str:
    """Called once per session with that session's input; injected as a user message."""
    return f'Ticket #{ticket_id} is still open.'


@mcp.tool
def search(q: str) -> str:
    """Completion tool offered to the model."""
    return f'Results for {q}'


@mcp.eval_tool
def grounded(answer: str) -> tuple[bool, float, str | None]:
    if not answer.strip():
        return False, 0.0, 'Answer is empty.'
    return True, 1.0, None


@mcp.post_tool
def audit(answer: str) -> None:
    return None


@mcp.none_tool
def ping() -> str:
    """Visible to generic MCP clients; Brawler agents ignore none tools."""
    return 'pong'


if __name__ == '__main__':
    mcp.run()
```

`mcp.run()` speaks stdio by default. Use FastMCP HTTP transports when you need a remote endpoint.

Example servers ship in the wheel as the `brawler_mcp_server_examples` package, with two console scripts:

```bash
uv run brawler-mcp-example      # minimal mixed-task example server (brawler_mcp_server_examples/example.py)
uv run brawler-mcp-task-server  # full task-detection & eval test server (brawler_mcp_server_examples/task_server.py)
```

Brawler's MCP integration tests start `brawler-mcp-task-server` by its script name.

---

## Wire contract

MCP `tools/list` has no task filter. Identity lives on each tool so any language client can list a subset after listing.

```json
{
  "name": "policies",
  "description": "Injected into the agent system prompt.",
  "_meta": {
    "mcp_server": {
      "task": "context",
      "context_mode": "global"
    },
    "fastmcp": {
      "tags": ["context"]
    }
  }
}
```

### `_meta.mcp_server`

| Field | Type | When |
| --- | --- | --- |
| `task` | `context` \| `completion` \| `evaluation` \| `post_tool` \| `none` | Always |
| `context_mode` | `global` \| `local` | Context only. `global` (default): called once per request, shared by every session, appended to the system prompt. `local`: called once per session with that session's input, injected as a user message before that session's user message. |

FastMCP also copies the task into `_meta.fastmcp.tags`. Clients may use either field. If both are missing, treat the tool as `completion`. If `task` is set to an unsupported value, treat the tool as `none`.

### Listing only context tools

```python
from fastmcp import Client
from brawler_mcp_server import tools_for_task

async with Client(mcp) as client:
    tools = await client.list_tools()
    context_tools = tools_for_task(tools, 'context')
```

In-process (no MCP round-trip):

```python
context_tools = await mcp.tools_by_task('context')
```

### Public API exports

The package root (`brawler_mcp_server`) exports:

- `BrawlerMCP` — `FastMCP` subclass with `@context_tool`, `@tool`, `@eval_tool`, `@post_tool`, `@none_tool`, and `tools_by_task`
- `AgentTask` — string enum of supported agent tasks (`context`, `completion`, `evaluation`, `post_tool`, `none`)
- `META_NAMESPACE` — metadata namespace key (`'mcp_server'`)
- `task_from_meta(meta, tags=None)` — resolve the `AgentTask` from a `_meta` dict and optional FastMCP tags
- `tool_task(tool)` — resolve the `AgentTask` for a FastMCP or MCP SDK tool object
- `tools_for_task(tools, task)` — filter a sequence of tools to those matching `task`

Test helpers live in `brawler_mcp_server.testkit`:

- `example_server()` — builds a mixed-task `BrawlerMCP` server for listing and call tests
- `call_text(result)` — extracts concatenated text from a FastMCP call result
- `json_payload(result)` — parses an evaluation tool result into `{"is_valid", "score", "feedback"}`

---

## Return types

| Decorator | Python return | On the wire |
| --- | --- | --- |
| `@context_tool` | `str` | Single text content |
| `@eval_tool` | `tuple[bool, float, str \| None]` (also `tuple[bool, float, str]` or `tuple[bool, float, None]`; runtime also accepts a `dict` with `is_valid`, `score` (`int \| float`), and `feedback`) | JSON `{"is_valid": bool, "score": float, "feedback": str \| null}` |
| `@post_tool` | `None` | Empty / ignored text |
| `@tool` / `@none_tool` | FastMCP default | FastMCP default |

Decorators check the annotation at registration time.

---

## Agent tasks (this package)

Router and skill are not included. Router is not a function-tool task on a Brawler agent, and skills are native Brawler tools rather than MCP tasks.

| Task | Decorator | Agent use |
| --- | --- | --- |
| `context` | `@context_tool` | Prompt / user-message injection |
| `completion` | `@tool` | Model-callable tools |
| `evaluation` | `@eval_tool` | After the final result |
| `post_tool` | `@post_tool` | Side effects after the result, before eval |
| `none` | `@none_tool` | Not used by Brawler agents |

---

## Using with Brawler

Register the server as an MCP resource on an agent the same way as any other MCP connection (`MCPClient.from_server` / `agent.mcp(...)` / `POST /mcps`). The persisted row stays `entity_type=mcp` with `task=completion` (the connection). Remote tools carry the task in `_meta.mcp_server`.

At run time the agent lists tools, keeps completion tools for the model, and calls context / post / eval tools at the matching pipeline stage.

`context_mode='local'` needs Brawler 0.28.0 or later. Earlier versions ignore the field and treat every context tool as global.

---

## Development

```bash
make install     # uv sync --frozen and install pre-commit hooks
make sync        # update local packages and uv.lock
make pre-commit  # run pre-commit hooks on all files
make format      # ruff format and autofix
make lint        # ruff format --check and ruff check
make typecheck   # pyright
make test        # pytest with coverage
make testcov     # test plus HTML and XML coverage reports
make all         # format, lint, typecheck, testcov
make clean       # remove build, cache, and coverage artifacts
```

If this repo is checked out as a submodule of brawler, run `uv run` and `make`
from this directory so commands use this package's own virtualenv.

CI (`.github/workflows/testing.yaml`) runs lint, pyright, and pytest on pull requests to `main`. The release workflow (`.github/workflows/release.yaml`) runs the same tests, builds the package, creates a GitHub release from `changelogs/v<version>.md`, and publishes to PyPI when a version tag is pushed.

### Releasing

1. Bump `version` in `pyproject.toml`.
2. Add `changelogs/v<version>.md` and make `changelogs/latest.md` an exact copy.
3. Merge `develop` into `main`, then tag the merged commit and push: `git tag v<version> && git push origin v<version>`.

Before the first PyPI publish, register a **trusted publisher** on [pypi.org](https://pypi.org) for project `brawler-mcp-server-python`: owner `DanielFloresDiaz`, repository `brawler-mcp-server-python`, workflow name `release.yaml`, environment blank. No API token secret is required.

After merging workflow changes, smoke-test locally with `uv build` and inspect `dist/`, then confirm the tag workflow uploads GitHub release assets and the new version appears on PyPI.

---

## License

Apache-2.0
