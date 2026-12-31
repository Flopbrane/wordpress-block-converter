"""図形コードと外部描画スクリプトの制限。"""

from __future__ import annotations

import json
import math
from pathlib import Path

from dictionaries.rule_loader import REPLACE_BLOCKS, load_json, load_json_path


def visual_options() -> dict:
    data = load_json(REPLACE_BLOCKS)
    if "visual_security" not in data:
        data = load_json_path(
            Path(__file__).resolve().parents[1] / "dictionaries" / REPLACE_BLOCKS
        )
    options = data["visual_security"]
    if (
        not isinstance(options, dict)
        or type(options.get("allow_external_scripts")) is not bool
    ):
        raise ValueError(
            "visual_security.allow_external_scriptsは真偽値にしてください。"
        )
    return options


def validate_visual_source(text: str, language: str) -> None:
    if len(text) > 50_000 or len(text.encode("utf-8")) > 200_000:
        raise ValueError("図形コードは5万文字・20万バイト以内にしてください。")
    if language in {"geojson", "topojson"}:
        try:
            data = json.loads(text)
        except (ValueError, RecursionError) as error:
            raise ValueError("地理データのJSONが不正です。") from error
        stack = [(data, 0)]
        count = 0
        while stack:
            value, depth = stack.pop()
            count += 1
            if depth > 64 or count > 10_000:
                raise ValueError("地理データの深さ・項目数が上限を超えています。")
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError("地理データに非有限数は使用できません。")
            children = (
                value.values()
                if isinstance(value, dict)
                else value
                if isinstance(value, list)
                else ()
            )
            stack.extend((child, depth + 1) for child in children)
    if language == "stl" and text.lower().count("facet normal") > 5_000:
        raise ValueError("STLの面数が上限を超えています。")
