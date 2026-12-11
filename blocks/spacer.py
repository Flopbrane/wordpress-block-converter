"""余白をWordPress Gutenberg向けHTMLに変換するモジュールです。"""

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

from dictionaries.rule_loader import render_template as _template


def create_spacer_block(height: int = 40) -> str:
    """余白をWordPress Gutenbergのspacerブロックに変換します。"""
    safe_height: int = min(max(height, 1), 400)
    return _template("blocks.spacer", "create_spacer_block", safe_height=safe_height)
