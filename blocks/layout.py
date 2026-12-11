"""LP向けレイアウトをWordPress Gutenberg向けHTMLに変換するモジュールです。"""

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

import json
from html import escape

from blocks.heading import create_heading_block
from blocks.image import create_image_block
from blocks.paragraph import create_paragraph_block
from dictionaries.rule_loader import render_template as _template


def create_media_text_block(
    image: str,
    alt: str = "",
    title: str = "",
    text: str = "",
    media_position: str = "left",
    media_width: int = 40,
    convert_inline_code: bool = False,
) -> str:
    """画像＋文章をWordPressのmedia-textブロックに変換します。"""
    safe_image = escape(image.strip(), quote=True)
    safe_alt = escape(alt.strip(), quote=True)
    safe_position = "right" if media_position == "right" else "left"
    safe_width = min(max(media_width, 20), 80)
    attributes = {
        "mediaPosition": safe_position,
        "mediaType": "image",
        "mediaWidth": safe_width,
    }
    attribute_text = json.dumps(attributes, ensure_ascii=False, separators=(",", ":"))
    content_blocks = []

    if title.strip():
        content_blocks.append(
            create_heading_block(title, 2, convert_inline_code=convert_inline_code)
        )
    if text.strip():
        content_blocks.append(
            create_paragraph_block(text, convert_inline_code=convert_inline_code)
        )

    content_html = "\n\n".join(content_blocks)
    return _template(
        "blocks.layout",
        "create_media_text_block",
        attribute_text=attribute_text,
        safe_image=safe_image,
        safe_alt=safe_alt,
        content_html=content_html,
    )


def create_image_columns_block(images: list[dict[str, str]], gap: str = "24px") -> str:
    """複数画像をWordPressのcolumnsブロックに変換します。"""
    clean_images = [
        image_data for image_data in images if image_data.get("image", "").strip()
    ]
    if not clean_images:
        return ""

    attributes = {"style": {"spacing": {"blockGap": _normalize_gap(gap)}}}
    attribute_text = json.dumps(attributes, ensure_ascii=False, separators=(",", ":"))
    column_blocks = []

    for image_data in clean_images:
        column_blocks.append(
            _template(
                "blocks.layout",
                "create_image_columns_block_2",
                value_1=create_image_block(
                    image_data.get("image", ""), image_data.get("alt", "")
                ),
            )
        )

    return (
        _template(
            "blocks.layout",
            "create_image_columns_block_3",
            attribute_text=attribute_text,
        )
        + "\n\n".join(column_blocks)
        + _template("blocks.layout", "create_image_columns_block")
    )


def create_float_image_block(
    image: str,
    alt: str = "",
    align: str = "left",
    width: int = 300,
) -> str:
    """文章回り込み用の画像ブロックを作ります。"""
    if not image.strip():
        return ""

    safe_image = escape(image.strip(), quote=True)
    safe_alt = escape(alt.strip(), quote=True)
    safe_align = "right" if align == "right" else "left"
    safe_width = min(max(width, 80), 1200)
    attributes = {
        "url": image.strip(),
        "alt": alt.strip(),
        "align": safe_align,
        "width": safe_width,
    }
    attribute_text = json.dumps(attributes, ensure_ascii=False, separators=(",", ":"))

    return _template(
        "blocks.layout",
        "create_float_image_block",
        attribute_text=attribute_text,
        safe_align=safe_align,
        safe_image=safe_image,
        safe_alt=safe_alt,
        safe_width=safe_width,
    )


def create_cta_block(
    title: str,
    text: str,
    button: str,
    url: str,
    convert_inline_code: bool = False,
) -> str:
    """CTAを見出し、段落、ボタンブロックに変換します。"""
    blocks = []
    if title.strip():
        blocks.append(
            create_heading_block(title, 2, convert_inline_code=convert_inline_code)
        )
    if text.strip():
        blocks.append(
            create_paragraph_block(text, convert_inline_code=convert_inline_code)
        )
    if button.strip() and url.strip():
        safe_url = escape(url.strip(), quote=True)
        safe_button = escape(button.strip())
        blocks.append(
            _template(
                "blocks.layout",
                "create_cta_block",
                safe_url=safe_url,
                safe_button=safe_button,
            )
        )

    return "\n\n".join(blocks)


def create_card_columns_block(
    cards: list[dict[str, str]],
    gap: str = "24px",
    convert_inline_code: bool = False,
) -> str:
    """カード型情報をcolumnsブロックに変換します。"""
    clean_cards = [
        card
        for card in cards
        if card.get("title", "").strip() or card.get("text", "").strip()
    ]
    if not clean_cards:
        return ""

    attributes = {"style": {"spacing": {"blockGap": _normalize_gap(gap)}}}
    attribute_text = json.dumps(attributes, ensure_ascii=False, separators=(",", ":"))
    column_blocks = []

    for card in clean_cards:
        card_blocks = []
        if card.get("title", "").strip():
            card_blocks.append(
                create_heading_block(
                    card["title"],
                    3,
                    convert_inline_code=convert_inline_code,
                )
            )
        if card.get("text", "").strip():
            card_blocks.append(
                create_paragraph_block(
                    card["text"],
                    convert_inline_code=convert_inline_code,
                )
            )
        column_blocks.append(
            _template("blocks.layout", "create_card_columns_block_4")
            + "\n\n".join(card_blocks)
            + _template("blocks.layout", "create_card_columns_block_3")
        )

    return (
        _template(
            "blocks.layout",
            "create_card_columns_block_2",
            attribute_text=attribute_text,
        )
        + "\n\n".join(column_blocks)
        + _template("blocks.layout", "create_card_columns_block")
    )


def _normalize_gap(gap: str) -> str:
    clean_gap = gap.strip()
    if clean_gap.isdigit():
        return f"{clean_gap}px"
    if clean_gap.endswith(("px", "em", "rem", "%")):
        return clean_gap
    return "24px"
