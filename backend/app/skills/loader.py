"""Load reviewed skill bundles without allowing manifest-controlled file escapes."""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator


_MAX_FILE_BYTES = 256 * 1024
_SAFE_NAME = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}$")
_ALLOWED_FIELDS = {
    "name", "display_name", "version", "category", "disease", "description",
    "required_capabilities", "risk_level", "human_review_required",
}


class _UniqueKeySafeLoader(yaml.SafeLoader):
    """Safe YAML loader that rejects duplicate mapping keys."""


def _construct_mapping(loader: _UniqueKeySafeLoader, node: yaml.MappingNode, deep: bool = False):
    mapping: dict[Any, Any] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise ValueError("duplicate YAML mapping key")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


_UniqueKeySafeLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping
)


@dataclass(frozen=True)
class SkillDefinition:
    name: str
    display_name: str
    version: str
    category: str
    description: str
    disease: str | None
    required_capabilities: tuple[str, ...]
    risk_level: str
    human_review_required: bool
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    path: str


class SkillRegistry:
    """Read-only registry populated from manifest/schema files under one root."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.skills: dict[str, SkillDefinition] = {}
        self.errors: list[str] = []

    def _read_limited(self, path: Path, skill_dir: Path) -> bytes:
        if path.is_symlink():
            raise ValueError("symbolic links are not allowed")
        resolved = path.resolve(strict=True)
        if not resolved.is_relative_to(skill_dir.resolve(strict=True)):
            raise ValueError("skill file escapes its directory")
        if not resolved.is_file():
            raise ValueError("skill resource is not a regular file")
        with resolved.open("rb") as stream:
            content = stream.read(_MAX_FILE_BYTES + 1)
        if len(content) > _MAX_FILE_BYTES:
            raise ValueError("skill resource exceeds size limit")
        return content

    @staticmethod
    def _ensure_local_references(value: Any) -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                if key in {"$ref", "$dynamicRef"} and (
                    not isinstance(child, str) or not child.startswith("#")
                ):
                    raise ValueError("external schema references are not allowed")
                SkillRegistry._ensure_local_references(child)
        elif isinstance(value, list):
            for child in value:
                SkillRegistry._ensure_local_references(child)

    def _schema_file(self, skill_dir: Path, filename: Any) -> dict[str, Any]:
        if not isinstance(filename, str) or not _SAFE_NAME.fullmatch(filename):
            raise ValueError("schema filename is invalid")
        if not filename.endswith(".json"):
            raise ValueError("schema filename must end in .json")
        content = self._read_limited(skill_dir / filename, skill_dir)
        schema = json.loads(content)
        if not isinstance(schema, dict):
            raise ValueError("schema root must be an object")
        self._ensure_local_references(schema)
        Draft202012Validator.check_schema(schema)
        return schema

    def reload(self) -> list[SkillDefinition]:
        loaded: dict[str, SkillDefinition] = {}
        errors: list[str] = []
        if self.root.is_symlink() or not self.root.is_dir():
            self.skills, self.errors = {}, ["skill root is not a regular directory"]
            return []

        root = self.root.resolve(strict=True)
        for current, dirs, files in os.walk(root, followlinks=False):
            current_path = Path(current)
            dirs[:] = sorted(d for d in dirs if not (current_path / d).is_symlink())
            if "manifest.yaml" not in files:
                continue
            manifest_path = current_path / "manifest.yaml"
            relative = manifest_path.relative_to(root).as_posix()
            try:
                raw = self._read_limited(manifest_path, current_path)
                data = yaml.load(raw, Loader=_UniqueKeySafeLoader)
                if not isinstance(data, dict):
                    raise ValueError("manifest root must be an object")
                required = {"name", "display_name", "version", "category", "input_schema", "output_schema"}
                if not required.issubset(data):
                    raise ValueError("manifest is missing required fields")
                if set(data) - (_ALLOWED_FIELDS | {"input_schema", "output_schema"}):
                    raise ValueError("manifest contains unsupported fields")
                name = data["name"]
                if not isinstance(name, str) or not _SAFE_NAME.fullmatch(name):
                    raise ValueError("skill name is invalid")
                if name in loaded:
                    raise ValueError("duplicate skill name")
                for field in ("display_name", "version", "category"):
                    if not isinstance(data[field], str) or not data[field].strip():
                        raise ValueError(f"{field} must be a non-empty string")
                capabilities = data.get("required_capabilities", [])
                if not isinstance(capabilities, list) or not all(
                    isinstance(value, str) and value.strip() for value in capabilities
                ):
                    raise ValueError("required_capabilities must be a list of strings")
                risk = data.get("risk_level", "low")
                if risk not in {"low", "medium", "high", "critical"}:
                    raise ValueError("risk_level is invalid")
                human_review = data.get("human_review_required", True)
                if not isinstance(human_review, bool):
                    raise ValueError("human_review_required must be boolean")

                input_schema = self._schema_file(current_path, data["input_schema"])
                output_schema = self._schema_file(current_path, data["output_schema"])
                description = data.get("description", "")
                disease = data.get("disease")
                if not isinstance(description, str):
                    raise ValueError("description must be a string")
                if disease is not None and not isinstance(disease, str):
                    raise ValueError("disease must be a string")
                item = SkillDefinition(
                    name=name,
                    display_name=data["display_name"],
                    version=data["version"],
                    category=data["category"],
                    description=description,
                    disease=disease,
                    required_capabilities=tuple(capabilities),
                    risk_level=risk,
                    human_review_required=human_review,
                    input_schema=input_schema,
                    output_schema=output_schema,
                    path=relative.rsplit("/", 1)[0] if "/" in relative else ".",
                )
                loaded[name] = item
            except Exception as exc:  # noqa: BLE001 - report a sanitized per-file failure
                errors.append(f"{relative}: {type(exc).__name__}")

        self.skills = loaded
        self.errors = errors
        return list(self.skills.values())

    def list_skills(self) -> list[SkillDefinition]:
        return list(self.skills.values())

    def get_skill(self, name: str) -> SkillDefinition | None:
        return self.skills.get(name)

    def find_by_category(self, category: str) -> list[SkillDefinition]:
        return [skill for skill in self.skills.values() if skill.category == category]

    def validate_input(self, name: str, value: Any) -> None:
        skill = self.get_skill(name)
        if skill is None:
            raise KeyError(name)
        Draft202012Validator(skill.input_schema).validate(value)

    def validate_output(self, name: str, value: Any) -> None:
        skill = self.get_skill(name)
        if skill is None:
            raise KeyError(name)
        Draft202012Validator(skill.output_schema).validate(value)
