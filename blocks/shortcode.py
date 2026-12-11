"""ショートコードをWordPress Gutenberg向けHTMLに変換するモジュールです。"""

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

from html import escape

from dictionaries.rule_loader import render_template as _template


def create_shortcode_block(shortcode_text: str) -> str:
    """ショートコードをWordPress Gutenbergのshortcodeブロックに変換します。"""
    safe_shortcode: str = escape(shortcode_text.strip())
    return _template(
        "blocks.shortcode", "create_shortcode_block", safe_shortcode=safe_shortcode
    )
