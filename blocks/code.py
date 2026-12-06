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

from blocks.html_block import create_html_block

HTML_ENTITY_PATTERN: re.Pattern[str] = re.compile(
    r"&(?:#[0-9]+|#x[0-9A-Fa-f]+|[A-Za-z][A-Za-z0-9]+);"
)
ESCAPED_HTML_TAG_PATTERN: re.Pattern[str] = re.compile(
    r"&lt;/?[A-Za-z][A-Za-z0-9:-]*(?:\s[^&<>]*)?&gt;"
)


def escape_html_text(text: str) -> str:
    """本文やHTML内の通常テキストをエスケープします。"""
    return escape(text, quote=True)


def escape_code_text(text: str) -> str:
    """コード表示用に、引用符は残してHTML特殊文字をエスケープします。"""
    if not ESCAPED_HTML_TAG_PATTERN.search(text):
        return escape(text, quote=False)

    parts: list[str] = []
    current_position = 0

    for entity_match in HTML_ENTITY_PATTERN.finditer(text):
        entity_text = entity_match.group(0)
        if not _is_html_entity(entity_text):
            continue

        parts.append(escape(text[current_position:entity_match.start()], quote=False))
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
    return (
        "<!-- wp:code -->\n"
        f'<pre class="wp-block-code"><code>{safe_text}</code></pre>\n'
        "<!-- /wp:code -->"
    )


def create_framed_code_html(text: str, language: str = "") -> str:
    """コードの空白を守りながら、装飾したHTML枠を作ります。"""
    safe_text = escape_code_text(text)
    language_class = (
        f' class="language-{escape(language, quote=True)}"'
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9_+.#-]*", language)
        else ""
    )
    frame_style = (
        "background-color:#f2f2f2;border:1px solid #999999;border-radius:8px;"
        "padding:16px;margin:1.5em 0;max-width:100%;box-sizing:border-box;"
    )
    pre_style = (
        "margin:0;overflow-x:auto;white-space:pre;font-family:monospace;"
        "font-size:18px;font-weight:700;line-height:1.7;color:#222222;"
        "background:transparent;border:0;padding:0;"
    )
    code_style = (
        "font-family:inherit;font-size:inherit;font-weight:inherit;"
        "line-height:inherit;white-space:inherit;color:inherit;background:transparent;padding:0;"
    )
    return (
        f'<div style="{frame_style}">\n'
        f'<pre style="{pre_style}"><code{language_class} style="{code_style}">'
        f"{safe_text}</code></pre>\n"
        "</div>"
    )


def create_framed_code_block(text: str, language: str = "") -> str:
    """Markdownのコードフェンスを装飾付きカスタムHTMLブロックにします。"""
    return create_html_block(create_framed_code_html(text, language))


def create_emphasis_code_block(text: str) -> str:
    """強調コードをstyle付きpre/codeのHTMLブロックに変換します。"""
    safe_text = escape_code_text(text.strip())
    style = (
        "display:inline-block;border:1px solid #999;padding:16px;"
        "border-radius:8px;background-color:#f9f9f9;"
    )
    return (
        "<!-- wp:html -->\n"
        f'<pre class="wp-block-code" style="{style}"><code>{safe_text}</code></pre>\n'
        "<!-- /wp:html -->"
    )
