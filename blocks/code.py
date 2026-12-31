"""コードをWordPress Gutenberg向けHTMLに変換するモジュールです。"""

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

import re
from html import escape
from html.entities import html5
from typing import Any

from blocks.html_block import create_html_block
from blocks.visual_security import validate_visual_source
from dictionaries.rule_loader import get_rule as _rule
from dictionaries.rule_loader import render_template as _template


def escape_html_text(text: str) -> str:
    """本文やHTML内の通常テキストをエスケープします。"""
    return escape(text, quote=True)


def escape_code_text(text: str) -> str:
    """コード表示用に、引用符は残してHTML特殊文字をエスケープします。"""
    if not _rule("blocks.code", "ESCAPED_HTML_TAG_PATTERN").search(text):
        return escape(text, quote=False)

    parts: list[str] = []
    current_position = 0

    for entity_match in _rule("blocks.code", "HTML_ENTITY_PATTERN").finditer(text):
        entity_text = entity_match.group(0)
        if not _is_html_entity(entity_text):
            continue

        parts.append(escape(text[current_position : entity_match.start()], quote=False))
        parts.append(entity_text)
        current_position = entity_match.end()

    parts.append(escape(text[current_position:], quote=False))
    return "".join(parts)


def _is_html_entity(entity_text: str) -> bool:
    if entity_text.startswith("&#"):
        return _is_numeric_html_entity(entity_text)
    return entity_text[1:] in html5


def _is_numeric_html_entity(entity_text: str) -> bool:
    try:
        if entity_text.lower().startswith("&#x"):
            int(entity_text[3:-1], 16)
        else:
            int(entity_text[2:-1], 10)
    except ValueError:
        return False
    return True


def create_code_block(text: str) -> str:
    """コードをWordPress Gutenbergのcodeブロックに変換します。"""
    safe_text = escape_code_text(text)
    return _template("blocks.code", "create_code_block", safe_text=safe_text)


def create_framed_code_html(text: str, language: str = "") -> str:
    """コードの空白を守りながら、装飾したHTML枠を作ります。"""
    visual = _rule("blocks.code", "VISUAL_FENCES").get(language.casefold())
    if visual:
        validate_visual_source(text, language.casefold())
        return (
            _template("blocks.code", visual["open"])
            + escape(text, quote=False)
            + _template("blocks.code", visual["close"])
        )

    safe_text = escape_code_text(text)
    language_class = (
        _template(
            "blocks.code",
            "create_framed_code_html_2",
            value_1=escape(language, quote=True),
        )
        if re.fullmatch(
            _rule("blocks.code", "create_framed_code_html_pattern_1"), language
        )
        else ""
    )
    frame_style = _template("blocks.code", "create_framed_code_html_frame_style")
    pre_style = _template("blocks.code", "create_framed_code_html_pre_style")
    code_style = _template("blocks.code", "create_framed_code_html_code_style")
    return _template(
        "blocks.code",
        "create_framed_code_html",
        frame_style=frame_style,
        pre_style=pre_style,
        language_class=language_class,
        code_style=code_style,
        safe_text=safe_text,
    )


def create_framed_code_block(text: str, language: str = "") -> str:
    """Markdownのコードフェンスを装飾付きカスタムHTMLブロックにします。"""
    return create_html_block(create_framed_code_html(text, language))


def create_emphasis_code_block(text: str) -> str:
    """強調コードをstyle付きpre/codeのHTMLブロックに変換します。"""
    safe_text = escape_code_text(text.strip())
    style = _template("blocks.code", "create_emphasis_code_block_style")
    return _template(
        "blocks.code", "create_emphasis_code_block", style=style, safe_text=safe_text
    )


def __getattr__(name: str) -> Any:
    """JSONの変換辞書を読み込みます。"""
    return _rule("blocks.code", name)
