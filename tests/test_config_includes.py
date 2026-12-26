from __future__ import annotations

import json

import pytest

from jexflow.config import ConfigLoader
from jexflow.errors import ConfigValidationError


def _write_config(path, config):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config), encoding="utf-8")


def test_included_flows_are_inlined_in_order_and_override_parent_variables(tmp_path):
    _write_config(
        tmp_path / "flows" / "common.json",
        {
            "name": "common",
            "variables": {"B": "included B", "C": "included C"},
            "steps": [{"id": "common_step"}],
        },
    )
    _write_config(
        tmp_path / "main.json",
        {
            "name": "main",
            "variables": {"A": "parent A", "B": "parent B", "C": "parent C"},
            "steps": [
                {"id": "before"},
                {"include": "flows/common.json"},
                {"id": "after"},
            ],
        },
    )

    config = ConfigLoader.load_from_file(tmp_path / "main.json")

    assert [step["id"] for step in config["steps"]] == ["before", "common_step", "after"]
    assert config["variables"] == {
        "A": "parent A",
        "B": "included B",
        "C": "included C",
    }


def test_nested_include_paths_are_relative_to_the_including_file(tmp_path):
    _write_config(
        tmp_path / "flows" / "nested" / "leaf.json",
        {"name": "leaf", "steps": [{"id": "leaf_step"}]},
    )
    _write_config(
        tmp_path / "flows" / "middle.json",
        {
            "name": "middle",
            "steps": [
                {"id": "middle_before"},
                {"include": "nested/leaf.json"},
                {"id": "middle_after"},
            ],
        },
    )
    _write_config(
        tmp_path / "main.json",
        {"name": "main", "steps": [{"include": "flows/middle.json"}]},
    )

    config = ConfigLoader.load_from_file(tmp_path / "main.json")

    assert [step["id"] for step in config["steps"]] == [
        "middle_before",
        "leaf_step",
        "middle_after",
    ]


def test_dictionary_config_resolves_include_relative_to_base_dir(tmp_path):
    _write_config(
        tmp_path / "flow.json",
        {"name": "flow", "steps": [{"id": "included_step"}]},
    )
    config = {
        "name": "main",
        "steps": [{"include": "flow.json"}],
    }

    resolved_config = ConfigLoader.load_from_dict(config, base_dir=tmp_path)

    assert [step["id"] for step in resolved_config["steps"]] == ["included_step"]
    assert config["steps"] == [{"include": "flow.json"}]


def test_include_cycle_raises_config_validation_error(tmp_path):
    _write_config(
        tmp_path / "first.json",
        {"name": "first", "steps": [{"include": "second.json"}]},
    )
    _write_config(
        tmp_path / "second.json",
        {"name": "second", "steps": [{"include": "first.json"}]},
    )

    with pytest.raises(ConfigValidationError, match="Circular flow include detected"):
        ConfigLoader.load_from_file(tmp_path / "first.json")


def test_missing_include_raises_config_validation_error(tmp_path):
    _write_config(
        tmp_path / "main.json",
        {"name": "main", "steps": [{"include": "missing.json"}]},
    )

    with pytest.raises(ConfigValidationError, match="Configuration file not found"):
        ConfigLoader.load_from_file(tmp_path / "main.json")


def test_duplicate_step_ids_across_included_flows_are_rejected(tmp_path):
    _write_config(
        tmp_path / "flow.json",
        {"name": "flow", "steps": [{"id": "shared_step"}]},
    )
    _write_config(
        tmp_path / "main.json",
        {
            "name": "main",
            "steps": [
                {"id": "shared_step"},
                {"include": "flow.json"},
            ],
        },
    )

    with pytest.raises(ConfigValidationError, match=r"Duplicate step id.*shared_step"):
        ConfigLoader.load_from_file(tmp_path / "main.json")


def test_include_step_rejects_other_step_properties(tmp_path):
    config = {
        "name": "main",
        "steps": [{"include": "flow.json", "id": "not_allowed"}],
    }

    with pytest.raises(ConfigValidationError):
        ConfigLoader.load_from_dict(config, base_dir=tmp_path)
