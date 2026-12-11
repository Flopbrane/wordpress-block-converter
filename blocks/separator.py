"""区切り線をWordPress Gutenberg向けHTMLに変換するモジュールです。"""

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

from dictionaries.rule_loader import render_template as _template


def create_separator_block() -> str:
    """区切り線をWordPress Gutenbergのseparatorブロックに変換します。"""
    return _template("blocks.separator", "create_separator_block")
