"""インラインテキストをWordPress Gutenberg向けHTMLに変換するモジュールです。"""

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

import re
from html import escape
from typing import Any, LiteralString

from blocks.anchor import is_valid_anchor
from blocks.readable_html import format_generated_breaks
from dictionaries.rule_loader import get_rule as _rule
from dictionaries.rule_loader import render_template as _template


def format_inline_text(
    text: str,
    line_break_html: str | None = None,
    convert_inline_code: bool = False,
    convert_inline_anchor: bool = False,
    convert_inline_image: bool = False,
    readable_breaks: bool = True,
) -> str:
    """本文中の文字を安全に整形し、リンクをHTMLに変換します。"""
    if line_break_html is None:
        line_break_html = _template("blocks.inline", "format_inline_text")
    parts = []
    current_position = 0

    inline_matches = _find_markdown_links(text)
    inline_matches.extend(_find_markdown_images(text))
    code_ranges = _inline_code_ranges(text)
    inline_matches.extend(
        (match.start(), match.end(), "target", match.group(1), match.group(2))
        for match in _rule("blocks.inline", "MARKDOWN_INLINE_TARGET_PATTERN").finditer(
            text
        )
        if not _is_inside_code(code_ranges, match.start())
        and not (match.start() > 0 and text[match.start() - 1] == "\\")
    )
    for start, end, kind, label, destination in sorted(inline_matches):
        if start < current_position:
            continue
        parts.append(
            _escape_and_link_urls(
                text[current_position:start],
                convert_inline_code=convert_inline_code,
            )
        )
        if kind == "image":
            parsed = _parse_link_destination(destination)
            if (
                convert_inline_image
                and parsed
                and _is_safe_markdown_image_url(parsed[0])
            ):
                parts.append(
                    _template(
                        "blocks.inline",
                        "format_inline_text_2",
                        value_1=escape(parsed[0], quote=True),
                        value_2=escape(label, quote=True),
                    )
                )
            else:
                parts.append(escape(text[start:end]))
        elif kind == "target":
            if convert_inline_anchor and is_valid_anchor(destination):
                parts.append(
                    _template(
                        "blocks.inline",
                        "format_inline_text_3",
                        value_1=escape(destination, quote=True),
                        value_2=escape(label),
                    )
                )
            else:
                parts.append(escape(text[start:end]))
        else:
            parsed = _parse_link_destination(destination)
            if parsed and _is_safe_markdown_link_url(parsed[0]):
                parts.append(_create_link_html(label, parsed[0], parsed[1]))
            else:
                parts.append(escape(text[start:end]))
        current_position = end

    parts.append(
        _escape_and_link_urls(
            text[current_position:],
            convert_inline_code=convert_inline_code,
        )
    )
    safe_text: LiteralString = "".join(parts)
    html = line_break_html.join(safe_text.splitlines())
    return format_generated_breaks(html) if readable_breaks else html


def has_inline_anchor(text: str) -> bool:
    """本文に変換可能な語句単位のリンク先があるか調べます。"""
    code_ranges = _inline_code_ranges(text)
    return any(
        is_valid_anchor(match.group(2))
        and not _is_inside_code(code_ranges, match.start())
        and not (match.start() > 0 and text[match.start() - 1] == "\\")
        for match in _rule("blocks.inline", "MARKDOWN_INLINE_TARGET_PATTERN").finditer(
            text
        )
    )


def has_inline_image(text: str) -> bool:
    """文章途中に変換可能な画像記法があるか調べます。"""
    return any(
        (parsed := _parse_link_destination(destination)) is not None
        and _is_safe_markdown_image_url(parsed[0])
        for _, _, _, _, destination in _find_markdown_images(text)
    )


def _find_markdown_links(text: str) -> list[tuple[int, int, str, str, str]]:
    """URL内の丸括弧を数えながら、リンクの終了位置を探します。"""
    links: list[tuple[int, int, str, str, str]] = []
    used_end = 0
    code_ranges = _inline_code_ranges(text)
    for match in _rule("blocks.inline", "MARKDOWN_LINK_START_PATTERN").finditer(text):
        if (
            match.start() < used_end
            or _is_inside_code(code_ranges, match.start())
            or (match.start() > 0 and text[match.start() - 1] == "\\")
        ):
            continue
        end = _find_link_end(text, match.end())
        if end is None:
            continue
        links.append(
            (match.start(), end, "link", match.group(1), text[match.end() : end - 1])
        )
        used_end = end
    return links


def _find_markdown_images(text: str) -> list[tuple[int, int, str, str, str]]:
    images: list[tuple[int, int, str, str, str]] = []
    used_end = 0
    code_ranges = _inline_code_ranges(text)
    for match in _rule("blocks.inline", "MARKDOWN_IMAGE_START_PATTERN").finditer(text):
        if (
            match.start() < used_end
            or _is_inside_code(code_ranges, match.start())
            or (match.start() > 0 and text[match.start() - 1] == "\\")
        ):
            continue
        end = _find_link_end(text, match.end())
        if end is None:
            continue
        images.append(
            (match.start(), end, "image", match.group(1), text[match.end() : end - 1])
        )
        used_end = end
    return images


def _inline_code_ranges(text: str) -> list[tuple[int, int]]:
    return [
        (match.start(), match.end())
        for match in _rule("blocks.inline", "INLINE_CODE_PATTERN").finditer(text)
    ]


def _is_inside_code(ranges: list[tuple[int, int]], position: int) -> bool:
    return any(start <= position < end for start, end in ranges)


def _find_link_end(text: str, position: int) -> int | None:
    depth = 1
    while position < len(text):
        character = text[position]
        if character == "\n":
            return None
        if character == "\\" and position + 1 < len(text):
            position += 2
            continue
        if character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
            if depth == 0:
                return position + 1
        position += 1
    return None


def _parse_link_destination(destination: str) -> tuple[str, str | None] | None:
    body = destination.strip()
    title_match = re.fullmatch(
        _rule("blocks.inline", "parse_link_destination_pattern_1"), body
    )
    title = title_match.group(2) if title_match else None
    url = title_match.group(1) if title_match else body
    if url.startswith("<") and url.endswith(">"):
        url = url[1:-1]
    if not url or any(character.isspace() for character in url):
        return None
    return url, title


def _escape_and_link_urls(text: str, convert_inline_code: bool = False) -> str:
    safe_text: str = escape(text)
    safe_text = _format_emphasis(safe_text, convert_inline_code=convert_inline_code)
    return _rule("blocks.inline", "URL_PATTERN").sub(
        lambda match: _create_link_html(match.group(0), match.group(0)), safe_text
    )


def _create_link_html(label: str, url: str, title: str | None = None) -> str:
    safe_label: str = escape(label.strip())
    safe_url: str = escape(url.strip(), quote=True)
    title_attribute = (
        _template(
            "blocks.inline", "create_link_html_2", value_1=escape(title, quote=True)
        )
        if title is not None
        else ""
    )
    return _template(
        "blocks.inline",
        "create_link_html",
        safe_url=safe_url,
        title_attribute=title_attribute,
        safe_label=safe_label,
    )


def _is_safe_markdown_link_url(url: str) -> bool:
    """ページ内・相対リンクと既知のURL方式だけを通します。"""
    lower_url = url.lower()
    if lower_url.startswith(("https://", "http://", "mailto:")):
        return True
    if url.startswith("#"):
        return len(url) > 1
    if url.startswith(("//", "\\")):
        return False
    return bool(url and ":" not in url.split("/", 1)[0])


def _is_safe_markdown_image_url(url: str) -> bool:
    if url.lower().startswith(("https://", "http://")):
        return True
    return not url.startswith(("#", "//", "\\")) and bool(
        url and ":" not in url.split("/", 1)[0]
    )


def _format_emphasis(text: str, convert_inline_code: bool = False) -> str:
    if not convert_inline_code:
        return _format_non_code_emphasis(text)
    parts: list[str] = []
    current_position = 0
    for code_match in _rule("blocks.inline", "INLINE_CODE_PATTERN").finditer(text):
        parts.append(
            _format_non_code_emphasis(text[current_position : code_match.start()])
        )
        parts.append(_replace_backticks_with_code_tag(code_match))
        current_position = code_match.end()
    parts.append(_format_non_code_emphasis(text[current_position:]))
    return "".join(parts)


def _format_non_code_emphasis(text: str) -> str:
    text = _rule("blocks.inline", "PREWP_BOLD_PATTERN").sub(
        _template("blocks.inline", "format_non_code_emphasis"), text
    )
    text = _rule("blocks.inline", "BOLD_PATTERN").sub(
        _template("blocks.inline", "format_non_code_emphasis_2"), text
    )
    text = _rule("blocks.inline", "ITALIC_PATTERN").sub(
        _template("blocks.inline", "format_non_code_emphasis_3"), text
    )
    return _rule("blocks.inline", "STRIKETHROUGH_PATTERN").sub(
        _template("blocks.inline", "format_non_code_emphasis_4"), text
    )


def _replace_backticks_with_code_tag(code_match: re.Match[str]) -> str:
    code_text = code_match.group(1)
    return _template(
        "blocks.inline", "replace_backticks_with_code_tag", code_text=code_text
    )


def __getattr__(name: str) -> Any:
    """JSONの変換辞書を読み込みます。"""
    return _rule("blocks.inline", name)
