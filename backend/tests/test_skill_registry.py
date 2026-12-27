from __future__ import annotations

import pytest

from app.skills.registry import SKILLS, SkillMeta, register


def test_register_attaches_metadata_and_updates_registry() -> None:
    meta = SkillMeta(
        name="example",
        description="Synthetic demonstration skill",
        prompt_version="0.1",
        input="ExampleInput",
        output="ExampleOutput",
    )

    @register(meta)
    def example_skill(value: str) -> str:
        return value

    assert example_skill("ok") == "ok"
    assert example_skill.meta == meta
    assert SKILLS["example"] == meta


def test_empty_skill_name_is_rejected() -> None:
    with pytest.raises(ValueError, match="skill name"):
        register(SkillMeta("", "example", "0.1", "Input", "Output"))



def test_duplicate_skill_name_is_rejected() -> None:
    meta = SkillMeta("duplicate", "Example", "0.1", "Input", "Output")

    @register(meta)
    def first() -> None:
        return None

    with pytest.raises(ValueError, match="already registered"):
        @register(meta)
        def second() -> None:
            return None

    assert SKILLS["duplicate"] == meta
