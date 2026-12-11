"""既存のWordPress HTMLにある旧式の表・リスト・装飾枠を移行します。"""

from __future__ import annotations

import re
from typing import Any

from blocks.html_block import create_html_block
from blocks.table import create_table_block
from dictionaries.rule_loader import get_rule as _rule


def migrate_existing_wordpress_blocks(load_file: str) -> str:
    """対応する旧コアブロックだけを単一のカスタムHTMLブロックへ変換します。"""
    stack: list[tuple[str, int, int]] = []
    candidates: list[tuple[int, int, str, str]] = []

    for comment in _rule(
        "converters.wordpress_block_migration", "BLOCK_COMMENT_PATTERN"
    ).finditer(load_file):
        name = comment.group("name").lower()
        if not comment.group("closing"):
            stack.append((name, comment.start(), comment.end()))
            continue
        if not stack or stack[-1][0] != name:
            # 不整合なブロック境界は推測で修復しない。
            continue
        _, start, content_start = stack.pop()
        if any(parent_name == "html" for parent_name, _, _ in stack):
            continue
        content = load_file[content_start : comment.start()]
        if _has_unsupported_child_blocks(content):
            continue
        if (
            (
                name == "table"
                and re.search(
                    _rule(
                        "converters.wordpress_block_migration",
                        "migrate_existing_wordpress_blocks_pattern_1",
                    ),
                    content,
                    re.IGNORECASE,
                )
            )
            or (
                name == "list"
                and re.search(
                    _rule(
                        "converters.wordpress_block_migration",
                        "migrate_existing_wordpress_blocks_pattern_2",
                    ),
                    content,
                    re.IGNORECASE,
                )
            )
            or (name == "group" and _is_static_styled_frame(content))
        ):
            candidates.append((start, comment.end(), name, content))

    selected: list[tuple[int, int, str, str]] = []
    for candidate in sorted(candidates, key=lambda item: (item[0], -item[1])):
        if selected and candidate[1] <= selected[-1][1]:
            continue
        selected.append(candidate)

    save_file = load_file
    for start, end, name, content in reversed(selected):
        clean_content = (
            _rule("converters.wordpress_block_migration", "BLOCK_COMMENT_PATTERN")
            .sub("", content)
            .strip()
        )
        replacement = (
            create_table_block(clean_content)
            if name == "table"
            else create_html_block(clean_content)
        )
        save_file = save_file[:start] + replacement + save_file[end:]
    return save_file


def _is_static_styled_frame(content: str) -> bool:
    """装飾されたdivかどうかを確認します。"""
    first_tag = _rule(
        "converters.wordpress_block_migration", "DIV_START_PATTERN"
    ).match(content)
    if first_tag is None:
        return False
    style = _rule("converters.wordpress_block_migration", "STYLE_PATTERN").search(
        first_tag.group(0)
    )
    classes = _rule("converters.wordpress_block_migration", "CLASS_PATTERN").search(
        first_tag.group(0)
    )
    has_frame_style = bool(
        (
            style
            and re.search(
                _rule(
                    "converters.wordpress_block_migration",
                    "is_static_styled_frame_pattern_1",
                ),
                style.group(2),
                re.IGNORECASE,
            )
        )
        or (
            classes
            and re.search(
                _rule(
                    "converters.wordpress_block_migration",
                    "is_static_styled_frame_pattern_2",
                ),
                classes.group(2),
            )
        )
    )
    return has_frame_style


def _has_unsupported_child_blocks(content: str) -> bool:
    """HTMLだけでは再現できない子ブロックを含むか確認します。"""
    if _rule(
        "converters.wordpress_block_migration", "SELF_CLOSING_BLOCK_PATTERN"
    ).search(content):
        return True
    return any(
        comment.group("name").lower()
        not in _rule("converters.wordpress_block_migration", "STATIC_FRAME_CHILDREN")
        for comment in _rule(
            "converters.wordpress_block_migration", "BLOCK_COMMENT_PATTERN"
        ).finditer(content)
    )


def __getattr__(name: str) -> Any:
    """JSONの変換辞書を読み込みます。"""
    return _rule("converters.wordpress_block_migration", name)
