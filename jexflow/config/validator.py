from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

import jsonschema

from jexflow.errors import ConfigValidationError

if TYPE_CHECKING:
    from os import PathLike

SCRAPER_CONFIG_SCHEMA: dict[str, Any] = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "ScraperConfig",
    "type": "object",
    "required": ["name", "steps"],
    "properties": {
        "name": {"type": "string"},
        "version": {"type": "string"},
        "variables": {
            "type": "object",
            "additionalProperties": {"type": "string"},
        },
        "steps": {
            "type": "array",
            "minItems": 1,
            "items": {"$ref": "#/definitions/step"},
        },
    },
    "additionalProperties": False,
    "definitions": {
        "step": {
            "type": "object",
            "oneOf": [
                {
                    "required": ["id"],
                    "not": {"required": ["include"]},
                },
                {
                    "required": ["include"],
                    "properties": {
                        "include": {"type": "string", "minLength": 1},
                    },
                    "additionalProperties": False,
                },
            ],
            "properties": {
                "id": {"type": "string"},
                "include": {"type": "string", "minLength": 1},
                "parser": {"type": "string"},
                "for_each": {"$ref": "#/definitions/for_each"},
                "request": {"$ref": "#/definitions/request"},
                "extract": {"$ref": "#/definitions/extract"},
                "fields": {
                    "type": "object",
                    "additionalProperties": {"$ref": "#/definitions/field"},
                },
                "conditions": {
                    "type": "array",
                    "items": {"$ref": "#/definitions/condition"},
                },
            },
            "additionalProperties": False,
        },
        "condition": {
            "oneOf": [
                {"$ref": "#/definitions/condition_leaf"},
                {"$ref": "#/definitions/condition_group"},
            ],
        },
        "condition_leaf": {
            "type": "object",
            "required": ["operator", "value"],
            "properties": {
                "field": {"type": "string"},
                "operator": {
                    "type": "string",
                    "enum": [
                        "contains",
                        "not_contains",
                        "equals",
                        "not_equals",
                        "bigger_than",
                        "smaller_than",
                    ],
                },
                "value": {},
            },
            "additionalProperties": False,
        },
        "condition_group": {
            "type": "object",
            "oneOf": [
                {
                    "required": ["any"],
                    "properties": {
                        "any": {
                            "type": "array",
                            "minItems": 1,
                            "items": {"$ref": "#/definitions/condition"},
                        },
                    },
                    "additionalProperties": False,
                },
                {
                    "required": ["all"],
                    "properties": {
                        "all": {
                            "type": "array",
                            "minItems": 1,
                            "items": {"$ref": "#/definitions/condition"},
                        },
                    },
                    "additionalProperties": False,
                },
            ],
        },
        "for_each": {
            "type": "object",
            "required": ["from"],
            "properties": {
                "from": {"type": "string"},
                "field": {"type": "string"},
                "sub_field": {"type": "string"},
                "delay": {"type": "number", "minimum": 0},
                "when": {"$ref": "#/definitions/condition"},
            },
            "additionalProperties": False,
        },
        "request": {
            "type": "object",
            "required": ["url"],
            "properties": {
                "method": {"type": "string", "default": "GET"},
                "url": {"type": "string"},
                "response_type": {"type": "string"},
                "headers": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                },
                "params": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                },
                "params_location": {
                    "type": "string",
                    "enum": ["query", "form"],
                    "default": "query",
                },
                "csrf_token": {"$ref": "#/definitions/csrf_token"},
                "timeout": {"type": "number", "minimum": 0},
                "retries": {"type": "integer", "minimum": 0},
                "retry": {"type": "integer", "minimum": 0},
                "retry_delay": {"type": "number", "minimum": 0},
            },
            "additionalProperties": False,
        },
        "csrf_token": {
            "type": "object",
            "required": ["url", "extract"],
            "properties": {
                "url": {"type": "string"},
                "method": {"type": "string", "default": "GET"},
                "extract": {"$ref": "#/definitions/extract"},
                "type": {"type": "string", "enum": ["text", "attribute"], "default": "text"},
                "attribute": {"type": "string"},
                "param_name": {"type": "string"},
                "header_name": {"type": "string"},
            },
            "additionalProperties": False,
        },
        "extract": {
            "type": "object",
            "required": ["selector"],
            "properties": {
                "selector": {"type": "string"},
                "selector_type": {
                    "type": "string",
                    "enum": ["xpath", "jsonpath", "json"],
                    "default": "xpath",
                },
            },
            "additionalProperties": False,
        },
        "field": {
            "type": "object",
            "oneOf": [
                {
                    "type": "object",
                    "required": ["extract"],
                    "properties": {
                        "extract": {"$ref": "#/definitions/extract"},
                        "type": {"type": "string", "enum": ["text", "attribute"], "default": "text"},
                        "attribute": {"type": "string"},
                        "transform": {
                            "type": "array",
                            "items": {
                                "oneOf": [
                                    {"type": "string"},
                                    {"type": "object"},
                                ],
                            },
                        },
                    },
                    "additionalProperties": False,
                },
                {
                    "type": "object",
                    "required": ["fields"],
                    "properties": {
                        "extract": {"$ref": "#/definitions/extract"},
                        "fields": {
                            "type": "object",
                            "additionalProperties": {"$ref": "#/definitions/field"},
                        },
                    },
                    "additionalProperties": False,
                },
            ],
        },
    },
}


class ConfigValidator:
    """Validates scraper configuration against JSON schema."""

    @staticmethod
    def validate(config: dict[str, Any]) -> None:
        """Validate the scraper configuration against the schema."""
        validator = jsonschema.Draft7Validator(SCRAPER_CONFIG_SCHEMA)
        errors = list(validator.iter_errors(config))
        if errors:
            error_messages = []
            for err in errors:
                path = ".".join(str(p) for p in err.path) if err.path else "root"
                error_messages.append(f"{path}: {err.message}")
            raise ConfigValidationError(
                f"Configuration validation failed with {len(errors)} error(s):\n" + "\n".join(error_messages),
                errors=error_messages,
            )


class ConfigLoader:
    """Loads and validates JSON scraper configurations."""

    @staticmethod
    def load_from_dict(
        config_dict: dict[str, Any],
        base_dir: str | PathLike[str] | None = None,
    ) -> dict[str, Any]:
        """Load and validate a scraper configuration from a dictionary.

        Include paths are resolved relative to ``base_dir`` or the current
        working directory when no base directory is supplied.
        """
        ConfigValidator.validate(config_dict)
        source_dir = Path(base_dir) if base_dir is not None else Path.cwd()
        return ConfigLoader._resolve_config(config_dict, source_dir.resolve(), ())

    @staticmethod
    def load_from_json(
        json_str: str,
        base_dir: str | PathLike[str] | None = None,
    ) -> dict[str, Any]:
        """Load and validate a scraper configuration from a JSON string."""
        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            msg = f"Invalid JSON format: {e}"
            raise ConfigValidationError(msg) from e
        return ConfigLoader.load_from_dict(data, base_dir=base_dir)

    @staticmethod
    def load_from_file(filepath: str | PathLike[str]) -> dict[str, Any]:
        """Load and validate a scraper configuration from a JSON file."""
        return ConfigLoader._load_file(Path(filepath), ())

    @staticmethod
    def _read_file(filepath: Path) -> dict[str, Any]:
        try:
            with filepath.open(encoding="utf-8") as config_file:
                data = json.load(config_file)
        except FileNotFoundError as e:
            msg = f"Configuration file not found: {filepath}"
            raise ConfigValidationError(msg) from e
        except json.JSONDecodeError as e:
            msg = f"Invalid JSON in configuration file '{filepath}': {e}"
            raise ConfigValidationError(msg) from e
        except OSError as e:
            msg = f"Unable to read configuration file '{filepath}': {e}"
            raise ConfigValidationError(msg) from e
        return data

    @staticmethod
    def _load_file(filepath: Path, active_paths: tuple[Path, ...]) -> dict[str, Any]:
        resolved_path = filepath.resolve()
        if resolved_path in active_paths:
            cycle = " -> ".join(str(path) for path in (*active_paths, resolved_path))
            msg = f"Circular flow include detected: {cycle}"
            raise ConfigValidationError(msg)

        config = ConfigLoader._read_file(resolved_path)
        ConfigValidator.validate(config)
        return ConfigLoader._resolve_config(
            config,
            resolved_path.parent,
            (*active_paths, resolved_path),
        )

    @staticmethod
    def _resolve_config(
        config: dict[str, Any],
        source_dir: Path,
        active_paths: tuple[Path, ...],
    ) -> dict[str, Any]:
        """Inline included flows while preserving step order and variable precedence."""
        resolved_config = dict(config)
        variables = dict(config.get("variables", {}))
        steps: list[dict[str, Any]] = []

        for step in config["steps"]:
            include_path = step.get("include")
            if include_path is None:
                steps.append(step)
                continue

            included_config = ConfigLoader._load_file(source_dir / include_path, active_paths)
            variables.update(included_config.get("variables", {}))
            steps.extend(included_config["steps"])

        resolved_config["steps"] = steps
        if "variables" in config or variables:
            resolved_config["variables"] = variables

        ConfigLoader._validate_unique_step_ids(steps)
        return resolved_config

    @staticmethod
    def _validate_unique_step_ids(steps: list[dict[str, Any]]) -> None:
        seen_ids: set[str] = set()
        duplicate_ids: set[str] = set()
        for step in steps:
            step_id = step["id"]
            if step_id in seen_ids:
                duplicate_ids.add(step_id)
            seen_ids.add(step_id)

        if duplicate_ids:
            duplicate_list = ", ".join(sorted(duplicate_ids))
            msg = f"Duplicate step id(s) after resolving flow includes: {duplicate_list}"
            raise ConfigValidationError(msg)
