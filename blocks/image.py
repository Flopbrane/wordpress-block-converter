"""画像をWordPress Gutenberg向けHTMLに変換するモジュールです。"""

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

import json
from html import escape

from dictionaries.rule_loader import render_template as _template


def create_image_block(src: str, alt: str = "") -> str:
    """画像URLをWordPress Gutenbergのimageブロックに変換します。"""
    safe_src: str = escape(src.strip(), quote=True)
    safe_alt: str = escape(alt.strip(), quote=True)
    attributes: dict[str, str] = {"url": src.strip(), "alt": alt.strip()}
    attribute_text: str = json.dumps(
        attributes, ensure_ascii=False, separators=(",", ":")
    )

    return _template(
        "blocks.image",
        "create_image_block",
        attribute_text=attribute_text,
        safe_src=safe_src,
        safe_alt=safe_alt,
    )
