"""Context task: system-prompt (global) or per-session user-message (local) injection, return ``str``."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Literal, TypeAlias, get_args

from brawler_mcp_server.utils import AgentTask, TaskHandler, require_return_type, wrap_checked

ContextMode: TypeAlias = Literal['global', 'local']
"""``'global'``: called once per request, result appended to the agent's system prompt.
``'local'``: called once per session with that session's input, result injected as a user message."""


class ContextTask(TaskHandler):
    """Validate and wrap context tools that must return ``str``."""

    task = AgentTask.CONTEXT
    label = 'Context tool'

    def __init__(self, *, context_mode: ContextMode = 'global') -> None:
        if context_mode not in get_args(ContextMode):
            raise ValueError(f'context_mode must be one of {list(get_args(ContextMode))}, got {context_mode!r}.')
        self.context_mode: ContextMode = context_mode

    def extra_meta(self) -> dict[str, Any]:
        return {'context_mode': self.context_mode}

    def check(self, fn: Callable[..., Any]) -> None:
        require_return_type(fn, str, label=self.label)

    def wrap(self, fn: Callable[..., Any]) -> Callable[..., Any]:
        name = getattr(fn, '__name__', '<tool>')

        def check(result: Any) -> str:
            if not isinstance(result, str):
                raise TypeError(f'{self.label} {name!r} must return str, got {type(result).__name__}.')
            return result

        return wrap_checked(fn, check)
