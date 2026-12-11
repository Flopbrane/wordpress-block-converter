"""HTMLをWordPress Gutenberg向けHTMLに変換するモジュールです。"""

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

from dictionaries.rule_loader import render_template as _template


def create_html_block(html_text: str) -> str:
    """HTMLをWordPress Gutenbergのcustom HTMLブロックに変換します。"""
    clean_html = html_text.strip()
    return _template("blocks.html_block", "create_html_block", clean_html=clean_html)
