from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import ValidationError

from app.skills.loader import SkillRegistry


def _bundle(root: Path, folder_name: str = "sample", skill_name: str = "sample") -> Path:
    folder = root / folder_name
    folder.mkdir(parents=True)
    (folder / "manifest.yaml").write_text(
        f"name: {skill_name}\ndisplay_name: Sample\nversion: 1.0.0\ncategory: common\n"
        "input_schema: input.json\noutput_schema: output.json\n",
        encoding="utf-8",
    )
    schema = {"type": "object", "properties": {"value": {"type": "string"}}, "required": ["value"]}
    (folder / "input.json").write_text(json.dumps(schema), encoding="utf-8")
    (folder / "output.json").write_text(json.dumps(schema), encoding="utf-8")
    return folder


def test_loads_bundle_and_validates_contracts(tmp_path: Path) -> None:
    _bundle(tmp_path)
    registry = SkillRegistry(tmp_path)
    skills = registry.reload()
    assert [skill.name for skill in skills] == ["sample"]
    registry.validate_input("sample", {"value": "ok"})
    registry.validate_output("sample", {"value": "ok"})
    with pytest.raises(ValidationError):
        registry.validate_input("sample", {"value": 3})


def test_rejects_manifest_path_traversal(tmp_path: Path) -> None:
    folder = _bundle(tmp_path)
    (tmp_path / "outside.json").write_text('{"type":"object"}', encoding="utf-8")
    manifest = (folder / "manifest.yaml").read_text(encoding="utf-8")
    (folder / "manifest.yaml").write_text(
        manifest.replace("input.json", "../outside.json"), encoding="utf-8"
    )
    registry = SkillRegistry(tmp_path)
    assert registry.reload() == []
    assert registry.errors == ["sample/manifest.yaml: ValueError"]


def test_rejects_duplicate_skill_names(tmp_path: Path) -> None:
    _bundle(tmp_path, "one")
    _bundle(tmp_path, "two")
    registry = SkillRegistry(tmp_path)
    assert len(registry.reload()) == 1
    assert registry.errors == ["two/manifest.yaml: ValueError"]


def test_rejects_oversized_schema(tmp_path: Path) -> None:
    folder = _bundle(tmp_path)
    (folder / "input.json").write_text(" " * (256 * 1024 + 1), encoding="utf-8")
    registry = SkillRegistry(tmp_path)
    assert registry.reload() == []
    assert registry.errors == ["sample/manifest.yaml: ValueError"]


def test_rejects_duplicate_yaml_keys(tmp_path: Path) -> None:
    folder = _bundle(tmp_path)
    manifest = (folder / "manifest.yaml").read_text(encoding="utf-8")
    (folder / "manifest.yaml").write_text(manifest + "name: overwritten\n", encoding="utf-8")
    registry = SkillRegistry(tmp_path)
    assert registry.reload() == []
    assert registry.errors == ["sample/manifest.yaml: ValueError"]


def test_rejects_external_schema_references(tmp_path: Path) -> None:
    folder = _bundle(tmp_path)
    (folder / "input.json").write_text(
        '{"$ref":"https://example.invalid/schema.json"}', encoding="utf-8"
    )
    registry = SkillRegistry(tmp_path)
    assert registry.reload() == []
    assert registry.errors == ["sample/manifest.yaml: ValueError"]


def test_error_messages_do_not_include_manifest_values(tmp_path: Path) -> None:
    folder = _bundle(tmp_path)
    (folder / "manifest.yaml").write_text(
        "name: private-patient-name\n: invalid", encoding="utf-8"
    )
    registry = SkillRegistry(tmp_path)
    registry.reload()
    assert "private-patient-name" not in " ".join(registry.errors)
