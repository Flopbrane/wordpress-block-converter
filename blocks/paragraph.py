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


def create_paragraph_block(
    text: str,
    line_break_html: str = "<br>",
    convert_inline_code: bool = False,
    anchor: str | None = None,
) -> str:
    """段落をWordPress Gutenbergのparagraphブロックに変換します。"""
    safe_text = format_inline_text(
        text.strip(),
        line_break_html=line_break_html,
        convert_inline_code=convert_inline_code,
    )
    if anchor is not None and is_valid_anchor(anchor):
        attributes = json.dumps({"anchor": anchor}, ensure_ascii=False, separators=(",", ":"))
        return (
            f"<!-- wp:paragraph {attributes} -->\n"
            f'<p id="{escape(anchor, quote=True)}">{safe_text}</p>\n'
            "<!-- /wp:paragraph -->"
        )
    return f"<!-- wp:paragraph -->\n<p>{safe_text}</p>\n<!-- /wp:paragraph -->"
