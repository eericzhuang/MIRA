from __future__ import annotations

from pathlib import Path

from app.skills.loader import SkillRegistry


def test_curated_common_skill_bundles_load_without_errors() -> None:
    repository_root = Path(__file__).resolve().parents[2]
    registry = SkillRegistry(repository_root / "skills")
    skills = registry.reload()
    assert registry.errors == []
    assert {skill.name for skill in skills} == {
        "case_summary",
        "doctor_report_writer",
        "evidence_chain_builder",
        "missing_information_checker",
    }
    assert all(skill.human_review_required for skill in skills)
