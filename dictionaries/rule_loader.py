"""編集可能なJSONから変換ルールとHTMLひな型を読み込みます。"""

from __future__ import annotations

import json
import re
import sys
from functools import lru_cache
from importlib import import_module
from pathlib import Path
from string import Formatter
from typing import Any

STANDARD_RULES = "standard_dict/standard_rules.json"
STANDARD_MARKERS = "standard_dict/standard_markers.json"
REPLACE_BLOCKS = "replace_dict/replace_blocks.json"
REPLACE_TABLES = "replace_dict/replace_tables.json"
_LEGACY_FILENAMES = {
    STANDARD_RULES: "conversion_rules.json",
    REPLACE_BLOCKS: "block_templates.json",
    REPLACE_TABLES: "table_block_templates.json",
}
_NEW_TEMPLATES = {
    ("blocks.table", "outer_border_suffix"),
    ("dictionaries.text_dict", "TEXT_LINE_BREAK_HTML"),
}
_NEW_RULES = {
    ("converters.markdown_it_converter", "TABLE_BOUNDARY_ROW"),
    ("converters.markdown_it_converter", "TABLE_BOUNDARY_DIVIDER"),
}
MAX_DICTIONARY_BYTES = 2 * 1024 * 1024
MAX_DICTIONARY_DEPTH = 64
MAX_DICTIONARY_NODES = 100_000
MAX_REGEX_CHARACTERS = 8192
MAX_TEMPLATE_RESULT = 64 * 1024 * 1024


def dictionary_path(name: str) -> Path:
    """exeと同じ階層の辞書を優先し、なければ同梱辞書を使います。"""
    if (
        Path(name).is_absolute()
        or ".." in Path(name).parts
        or "\\" in name
        or ":" in name
        or "\x00" in name
    ):
        raise ValueError("辞書名は辞書フォルダー内の相対パスにしてください。")
    if getattr(sys, "frozen", False):
        external = Path(sys.executable).resolve().parent / "dictionaries"
        if external.is_dir():
            current = external / name
            if current.exists():
                return current
            legacy_name = _LEGACY_FILENAMES.get(name)
            if legacy_name is not None and (external / legacy_name).exists():
                return external / legacy_name
            if name != STANDARD_MARKERS:
                return current
    return Path(__file__).resolve().parent / name


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"キーが重複しています: {key}")
        result[key] = value
    return result


@lru_cache(maxsize=16)
def _read_json(
    load_file_path: Path, modified: int, size: int, changed: int
) -> dict[str, Any]:
    del modified, size, changed
    try:
        with load_file_path.open("rb") as load_file:
            load_bytes = load_file.read(MAX_DICTIONARY_BYTES + 1)
        if len(load_bytes) > MAX_DICTIONARY_BYTES:
            raise ValueError("辞書サイズが上限を超えています。")
        load_data = json.loads(
            load_bytes.decode("utf-8-sig"),
            object_pairs_hook=_unique_object,
            parse_constant=_invalid_constant,
        )
        _validate_json_structure(load_data)
    except (ValueError, OSError, RecursionError) as error:
        raise ValueError(
            f"変換辞書を読み込めません: {load_file_path}\n{error}"
        ) from error
    if not isinstance(load_data, dict):
        raise TypeError(
            f"変換辞書の先頭はJSONオブジェクトにしてください: {load_file_path}"
        )
    return load_data


def _invalid_constant(value: str) -> Any:
    raise ValueError("辞書に非有限数は使用できません。")


def _validate_json_structure(load_data: Any) -> None:
    stack = [(load_data, 0)]
    nodes = 0
    while stack:
        value, depth = stack.pop()
        nodes += 1
        if depth > MAX_DICTIONARY_DEPTH or nodes > MAX_DICTIONARY_NODES:
            raise ValueError("辞書の階層・項目数が上限を超えています。")
        children = (
            value.values()
            if isinstance(value, dict)
            else value
            if isinstance(value, list)
            else ()
        )
        stack.extend((child, depth + 1) for child in children)


def load_json(name: str) -> dict[str, Any]:
    return load_json_path(dictionary_path(name))


def load_json_path(load_file_path: Path) -> dict[str, Any]:
    """更新日時が変わったファイルを再読込します。"""
    try:
        info = load_file_path.stat()
    except OSError as error:
        raise ValueError(f"変換辞書が見つかりません: {load_file_path}") from error
    if info.st_size > MAX_DICTIONARY_BYTES:
        raise ValueError(f"辞書サイズが上限を超えています: {load_file_path}")
    return _read_json(load_file_path, info.st_mtime_ns, info.st_size, info.st_ctime_ns)


def get_rule(section: str, name: str, _seen: tuple[str, ...] = ()) -> Any:
    """記法・色・変換先関数などをJSONから取得します。"""
    key = section + "." + name
    if len(_seen) > MAX_DICTIONARY_DEPTH:
        raise ValueError("辞書の参照階層が上限を超えています。")
    if name.startswith("__"):
        raise AttributeError(name)
    if key in _seen:
        raise ValueError(f"変換辞書の参照が循環しています: {key}")
    data = load_json(STANDARD_RULES)
    if (section, name) in _NEW_RULES and name not in data.get(section, {}):
        data = load_json_path(Path(__file__).resolve().parent / STANDARD_RULES)
    if section not in data:
        raise AttributeError(f"変換辞書に項目がありません: {key}")
    if not isinstance(data[section], dict):
        raise TypeError(f"{STANDARD_RULES}: {section} はJSONオブジェクトにしてください")
    if name not in data[section]:
        raise AttributeError(f"変換辞書に項目がありません: {key}")
    try:
        return _decode(data[section][name], (*_seen, key))
    except (TypeError, KeyError, AttributeError, ImportError, re.error) as error:
        raise ValueError(f"{STANDARD_RULES} の値が不正です: {key}\n{error}") from error


def _decode(value: Any, seen: tuple[str, ...]) -> Any:
    if isinstance(value, list):
        return [_decode(item, seen) for item in value]
    if not isinstance(value, dict):
        return value
    if "$ref" in value:
        section, name = value["$ref"].rsplit(".", 1)
        return get_rule(section, name, seen)
    kind = value.get("$type")
    if kind == "template":
        section, name = value["name"].rsplit(".", 1)
        return render_template(section, name)
    if kind == "regex":
        flags = 0
        for flag in value.get("flags", []):
            if flag not in ("IGNORECASE", "MULTILINE", "DOTALL", "ASCII", "VERBOSE"):
                raise ValueError(f"未対応の正規表現フラグ: {flag}")
            flags |= getattr(re, flag)
        pattern = _decode(value["pattern"], seen)
        if not isinstance(pattern, str) or len(pattern) > MAX_REGEX_CHARACTERS:
            raise ValueError(
                "辞書の正規表現が文字列ではないか、長さ上限を超えています。"
            )
        return re.compile(pattern, flags)
    if kind == "converter":
        module, name = value["name"].split(":", 1)
        if not re.fullmatch(r"blocks\.[a-z_]+", module) or not re.fullmatch(
            r"create_[a-z_]+", name
        ):
            raise ValueError(f"未対応の変換関数: {value['name']}")
        return getattr(import_module(module), name)
    if kind in ("set", "tuple", "mapping", "union", "join"):
        items = [_decode(item, seen) for item in value["items"]]
        if kind == "set":
            return set(items)
        if kind == "tuple":
            return tuple(items)
        if kind == "mapping":
            return dict(items)
        if kind == "union":
            return set().union(*items)
        return "".join(items)
    if kind is not None:
        raise ValueError(f"未対応の変換辞書データ型: {kind}")
    return {key: _decode(item, seen) for key, item in value.items()}


def render_template(section: str, name: str, **values: Any) -> str:
    """Pythonでエスケープ済みの値をHTMLひな型へ埋め込みます。"""
    try:
        data = load_json(REPLACE_BLOCKS)
        if (section, name) in _NEW_TEMPLATES and name not in data.get(section, {}):
            # Distributions can keep an editable dictionary from an older build.
            data = load_json_path(Path(__file__).resolve().parent / REPLACE_BLOCKS)
        template = data[section][name]
        if not isinstance(template, str):
            raise TypeError("ひな型は文字列にしてください")
        estimated_length = len(template)
        for _, field, spec, conversion in Formatter().parse(template):
            if field is not None and (not field.isidentifier() or spec or conversion):
                raise ValueError(
                    f"ひな型の差し込みは {{名前}} の形式にしてください: {field}"
                )
            if field is not None:
                estimated_length += len(str(values[field]))
                if estimated_length > MAX_TEMPLATE_RESULT:
                    raise ValueError("ひな型の展開結果が上限を超えています。")
        return template.format_map(values)
    except (KeyError, ValueError, TypeError) as error:
        raise ValueError(
            f"{REPLACE_BLOCKS} のひな型が不正です: {section}.{name}\n{error}"
        ) from error
