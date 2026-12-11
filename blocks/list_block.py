"""箇条書きをWordPress Gutenberg向けHTMLに変換するモジュールです。"""

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

from typing import Any, Literal

from blocks.html_block import create_html_block
from blocks.inline import format_inline_text
from dictionaries.rule_loader import get_rule as _rule
from dictionaries.rule_loader import render_template as _template


def create_list_block(
    items: list[str],
    ordered: bool = False,
    use_html_block: bool = False,
    convert_inline_code: bool = False,
) -> str:
    """箇条書きをWordPress Gutenbergのlistブロックに変換します。"""
    tag_name: Literal["ol", "ul"] = "ol" if ordered else "ul"
    safe_items: list[str] = [
        format_inline_text(item.strip(), convert_inline_code=convert_inline_code)
        for item in items
        if item.strip()
    ]

    list_items = "\n".join(
        _template("blocks.list_block", "create_list_block", item=item)
        for item in safe_items
    )
    class_attribute = (
        "" if use_html_block else _template("blocks.list_block", "create_list_block_2")
    )
    list_html = _template(
        "blocks.list_block",
        "create_list_block_list_html",
        tag_name=tag_name,
        class_attribute=class_attribute,
        list_items=list_items,
    )
    return create_html_block(list_html)


def normalize_adjacent_list_blocks(save_file: str) -> str:
    """隣接した同種のlistブロックを、完全一致置換で1つのlistへ寄せます。"""
    save_file = save_file.replace(
        _rule("blocks.list_block", "ADJACENT_UNORDERED_LIST_BLOCK_PATTERN"), "\n\n"
    )
    return save_file.replace(
        _rule("blocks.list_block", "ADJACENT_ORDERED_LIST_BLOCK_PATTERN"), "\n\n"
    )


def __getattr__(name: str) -> Any:
    """JSONの変換辞書を読み込みます。"""
    return _rule("blocks.list_block", name)
