"""箇条書きをWordPress Gutenberg向けHTMLに変換するモジュールです。"""
#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

from typing import Literal

from blocks.html_block import create_html_block
from blocks.inline import format_inline_text

ADJACENT_UNORDERED_LIST_BLOCK_PATTERN = (
    "</ul>\n"
    "<!-- /wp:html -->\n\n"
    "<!-- wp:html -->\n"
    '<ul class="wp-block-list">'
)
ADJACENT_ORDERED_LIST_BLOCK_PATTERN = (
    "</ol>\n"
    "<!-- /wp:html -->\n\n"
    "<!-- wp:html -->\n"
    '<ol class="wp-block-list">'
)


def create_list_block(
    items: list[str],
    ordered: bool = False,
    use_html_block: bool = False,
    convert_inline_code: bool = False,
) -> str:
    """箇条書きをWordPress Gutenbergのlistブロックに変換します。"""
    tag_name: Literal['ol', 'ul'] = "ol" if ordered else "ul"
    safe_items: list[str] = [
        format_inline_text(item.strip(), convert_inline_code=convert_inline_code)
        for item in items
        if item.strip()
    ]

    list_items = "\n".join(f"<li>{item}</li>" for item in safe_items)
    class_attribute = "" if use_html_block else ' class="wp-block-list"'
    list_html = f"<{tag_name}{class_attribute}>\n{list_items}\n</{tag_name}>"
    return create_html_block(list_html)


def normalize_adjacent_list_blocks(save_file: str) -> str:
    """隣接した同種のlistブロックを、完全一致置換で1つのlistへ寄せます。"""
    save_file = save_file.replace(ADJACENT_UNORDERED_LIST_BLOCK_PATTERN, "\n\n")
    return save_file.replace(ADJACENT_ORDERED_LIST_BLOCK_PATTERN, "\n\n")
