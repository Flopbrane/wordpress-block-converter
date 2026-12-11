"""段落をWordPress Gutenberg向けHTMLに変換するモジュールです。"""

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
from dictionaries.rule_loader import render_template as _template


def create_paragraph_block(
    text: str,
    line_break_html: str | None = None,
    convert_inline_code: bool = False,
    anchor: str | None = None,
) -> str:
    """段落をWordPress Gutenbergのparagraphブロックに変換します。"""
    if line_break_html is None:
        line_break_html = _template("blocks.paragraph", "create_paragraph_block")
    safe_text = format_inline_text(
        text.strip(),
        line_break_html=line_break_html,
        convert_inline_code=convert_inline_code,
    )
    if anchor is not None and is_valid_anchor(anchor):
        attributes = json.dumps(
            {"anchor": anchor}, ensure_ascii=False, separators=(",", ":")
        )
        return _template(
            "blocks.paragraph",
            "create_paragraph_block_3",
            attributes=attributes,
            value_2=escape(anchor, quote=True),
            safe_text=safe_text,
        )
    return _template(
        "blocks.paragraph", "create_paragraph_block_2", safe_text=safe_text
    )
