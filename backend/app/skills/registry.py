"""Small in-process registry for versioned, callable skill metadata."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, TypeVar, cast

F = TypeVar("F", bound=Callable[..., Any])


@dataclass(frozen=True)
class SkillMeta:
    name: str
    description: str
    prompt_version: str
    input: str
    output: str


SKILLS: dict[str, SkillMeta] = {}


def register(meta: SkillMeta) -> Callable[[F], F]:
    """Register metadata and attach it to the decorated callable."""
    if not meta.name.strip():
        raise ValueError("skill name must not be empty")

    def decorator(fn: F) -> F:
        if meta.name in SKILLS:
            raise ValueError("skill name is already registered")
        SKILLS[meta.name] = meta
        setattr(fn, "meta", meta)
        return cast(F, fn)

    return decorator
