"""ファイル形式の確認とconverter選択を担当するモジュールです。"""

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

import csv
import json
from collections.abc import Callable
from io import StringIO
from pathlib import Path
from typing import Any

import dictionaries.html_dict as html_rules
import dictionaries.json_dict as json_rules
import dictionaries.markdown_dict as markdown_rules
import dictionaries.separated_values_dict as separated_values_rules
import dictionaries.text_dict as text_rules
import dictionaries.wp_txt_dict as wp_txt_rules
from converters.html_converter import (
    convert_html_to_gutenberg,
    convert_source_html_to_gutenberg,
)
from converters.json_converter import convert_json_to_gutenberg
from converters.markdown_converter import convert_markdown_to_gutenberg
from converters.separated_values_converter import convert_separated_values_to_gutenberg
from converters.text_converter import convert_text_to_gutenberg
from converters.wordpress_block_migration import migrate_existing_wordpress_blocks
from converters.wp_txt_converter import convert_wp_txt_to_gutenberg
from dictionaries.rule_loader import get_rule as _rule


# pylint: disable-next=too-many-return-statements
def select_converter(
    load_file_path: str | Path,
    load_file: str | None = None,
) -> Callable[[str], str]:
    """load_file_pathと内容から、適切なconverterを返します。"""
    file_extension: str = Path(load_file_path).suffix.lower()
    if file_extension in wp_txt_rules.WP_TXT_EXTENSIONS:
        return convert_wp_txt_to_gutenberg
    if file_extension in html_rules.HTML_SOURCE_EXTENSIONS:
        return convert_source_html_to_gutenberg
    if load_file is not None and _looks_like_existing_wordpress_html(
        load_file, file_extension
    ):
        return keep_existing_wordpress_html
    if load_file is not None:
        content_converter: Callable[[str], str] | None = _select_converter_by_content(
            load_file,
            file_extension,
        )
        if content_converter is not None:
            return content_converter

    if file_extension in text_rules.TEXT_EXTENSIONS:
        return convert_text_to_gutenberg
    if file_extension in markdown_rules.MARKDOWN_EXTENSIONS:
        return convert_markdown_to_gutenberg
    if file_extension in html_rules.HTML_EXTENSIONS:
        return convert_html_to_gutenberg
    if file_extension in json_rules.JSON_EXTENSIONS:
        return convert_json_to_gutenberg
    if file_extension in separated_values_rules.SEPARATED_VALUES_EXTENSIONS:
        return lambda load_file_text: convert_separated_values_to_gutenberg(
            load_file_text,
            file_extension=file_extension,
        )

    supported_extensions: list[str] = sorted(
        text_rules.TEXT_EXTENSIONS
        | wp_txt_rules.WP_TXT_EXTENSIONS
        | markdown_rules.MARKDOWN_EXTENSIONS
        | html_rules.HTML_EXTENSIONS
        | json_rules.JSON_EXTENSIONS
        | separated_values_rules.SEPARATED_VALUES_EXTENSIONS
    )
    raise ValueError(
        f"対応していないファイル形式です。対応拡張子: {', '.join(supported_extensions)}"
    )


def keep_existing_wordpress_html(load_file: str) -> str:
    """既存のWordPress HTMLを保持し、旧式の表・リスト・装飾枠だけ移行します。"""
    return migrate_existing_wordpress_blocks(load_file)


# pylint: disable-next=too-many-return-statements
def _select_converter_by_content(
    load_file: str,
    file_extension: str,
) -> Callable[[str], str] | None:
    if _looks_like_existing_wordpress_html(load_file, file_extension):
        return keep_existing_wordpress_html
    if _looks_like_markdown(load_file):
        return convert_markdown_to_gutenberg
    if _looks_like_json(load_file):
        return convert_json_to_gutenberg
    if _looks_like_html(load_file):
        return convert_source_html_to_gutenberg
    if _looks_like_wp_txt(load_file):
        return convert_wp_txt_to_gutenberg
    # 表だけの.mdはCSV/PSVに見えてもMarkdownの配置行を優先します。
    if file_extension in markdown_rules.MARKDOWN_EXTENSIONS:
        return convert_markdown_to_gutenberg
    if _looks_like_separated_values(load_file):
        return lambda load_file_text: convert_separated_values_to_gutenberg(
            load_file_text,
            file_extension=".csv",
        )

    return None


def _looks_like_existing_wordpress_html(load_file: str, file_extension: str) -> bool:
    first_line: str = _first_non_empty_line(load_file)
    if first_line and _rule("file_checker", "WORDPRESS_BLOCK_START_PATTERN").search(
        first_line
    ):
        return True

    return file_extension == ".wp_html" and bool(
        _rule("file_checker", "WORDPRESS_BLOCK_COMMENT_PATTERN").search(load_file)
    )


def _looks_like_markdown(load_file: str) -> bool:
    first_line = _first_non_empty_line(load_file)
    if first_line and _rule("file_checker", "MARKDOWN_HEADING_PATTERN").match(first_line):
        return True
    # フェンス内にあるSVGやHTMLタグで、原稿全体をHTMLと誤判定しない。
    fence = _rule("converters.markdown_role_markers", "FENCE_PATTERN")
    return any(fence.match(line.lstrip(" \t>")) for line in load_file.splitlines())


def _looks_like_html(load_file: str) -> bool:
    if _rule("file_checker", "WORDPRESS_BLOCK_COMMENT_PATTERN").search(load_file):
        return False

    first_line = _first_non_empty_line(load_file)
    if first_line and _rule("file_checker", "HTML_DOCTYPE_PATTERN").match(first_line):
        return True

    return bool(
        _rule("file_checker", "HTML_TAG_PATTERN").search(_sample_text(load_file))
    )


def _looks_like_json(load_file: str) -> bool:
    stripped_file = load_file.strip()
    if not stripped_file or stripped_file[0] not in "{[":
        return False

    try:
        json.loads(stripped_file)
    except json.JSONDecodeError:
        return False

    return True


def _looks_like_wp_txt(load_file: str) -> bool:
    for line in _non_empty_lines(load_file, limit=10):
        stripped_line = line.strip()
        if stripped_line in {
            wp_txt_rules.WP_TXT_CODE_START,
            wp_txt_rules.WP_TXT_CODE_START_EN,
            wp_txt_rules.WP_TXT_BOX_START,
            wp_txt_rules.WP_TXT_BOX_START_EN,
            wp_txt_rules.WP_TXT_HTML_EXEC_START,
            wp_txt_rules.WP_TXT_LIST_START,
            wp_txt_rules.WP_TXT_LIST_START_EN,
            wp_txt_rules.WP_TXT_NOTICE_START,
            wp_txt_rules.WP_TXT_NOTICE_START_EN,
            wp_txt_rules.WP_TXT_ORDERED_LIST_START,
            wp_txt_rules.WP_TXT_ORDERED_LIST_START_EN,
            wp_txt_rules.WP_TXT_STEPS_START,
            wp_txt_rules.WP_TXT_STEPS_START_EN,
            wp_txt_rules.WP_TXT_SUPPLEMENT_START,
            wp_txt_rules.WP_TXT_SUPPLEMENT_START_EN,
            wp_txt_rules.WP_TXT_TABLE_START,
            wp_txt_rules.WP_TXT_TABLE_START_EN,
        }:
            return True
        if wp_txt_rules.WP_TXT_IMAGE_ROW_PATTERN.match(stripped_line):
            return True
        if wp_txt_rules.WP_TXT_HEADING_PATTERN.match(
            stripped_line
        ) or wp_txt_rules.WP_TXT_SUBHEADING_PATTERN.match(stripped_line):
            return True

    return False


def _looks_like_separated_values(load_file: str) -> bool:
    sample_lines = _non_empty_lines(load_file, limit=10)
    if len(sample_lines) < _rule("file_checker", "CSV_MIN_ROWS"):
        return False

    sample = "\n".join(sample_lines)
    try:
        dialect = csv.Sniffer().sniff(
            sample, delimiters=separated_values_rules.SNIFF_DELIMITERS
        )
    except csv.Error:
        return False

    reader = csv.reader(StringIO(sample), delimiter=dialect.delimiter)
    rows = [
        [cell.strip() for cell in row]
        for row in reader
        if any(cell.strip() for cell in row)
    ]
    if len(rows) < _rule("file_checker", "CSV_MIN_ROWS"):
        return False

    first_width = len(rows[0])
    if first_width < _rule("file_checker", "CSV_MIN_COLUMNS"):
        return False

    return all(len(row) == first_width for row in rows[1:])


def _first_non_empty_line(load_file: str) -> str:
    lines = _non_empty_lines(load_file, limit=1)
    return lines[0] if lines else ""


def _non_empty_lines(load_file: str, limit: int) -> list[str]:
    lines: list[str] = []
    for line in load_file.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if not line.strip():
            continue

        lines.append(line)
        if len(lines) >= limit:
            break

    return lines


def _sample_text(load_file: str) -> str:
    return "\n".join(_non_empty_lines(load_file, limit=10))


def __getattr__(name: str) -> Any:
    """JSONの変換辞書を読み込みます。"""
    return _rule("file_checker", name)
