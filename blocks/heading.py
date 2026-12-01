"""見出しをWordPress Gutenberg向けHTMLに変換するモジュールです。"""
#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

import json
from html import escape

from blocks.anchor import is_valid_anchor
from blocks.inline import format_inline_text


def create_heading_block(
    text: str, level: int = 2, convert_inline_code: bool = False, anchor: str | None = None,
) -> str:
    """見出しをWordPress Gutenbergのheadingブロックに変換します。"""
    safe_level = min(max(level, 1), 6)
    safe_text = format_inline_text(text.strip(), convert_inline_code=convert_inline_code)
    attributes: dict[str, int | str] = {"level": safe_level}
    anchor_html = ""
    if anchor is not None and is_valid_anchor(anchor):
        attributes["anchor"] = anchor
        anchor_html = f' id="{escape(anchor, quote=True)}"'
    block_attributes = json.dumps(attributes, ensure_ascii=False, separators=(",", ":"))

    return (
        f'<!-- wp:heading {block_attributes} -->\n'
        f'<h{safe_level} class="wp-block-heading"{anchor_html}>{safe_text}</h{safe_level}>\n'
        "<!-- /wp:heading -->"
    )
