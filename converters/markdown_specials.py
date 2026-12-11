"""Markdown標準外のWordPress記法と囲み枠用の参照リンクを扱います。"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any, cast

import dictionaries.html_dict as html_rules
import dictionaries.markdown_dict as markdown_rules
from blocks.code import create_code_block
from blocks.paragraph import create_paragraph_block
from dictionaries.rule_loader import get_rule as _rule
from dictionaries.rule_loader import render_template as _template


def prepare_reference_links(load_file: str) -> str:
    """独自の囲み枠本文でも参照リンクを使えるよう事前に展開します。"""
    references: dict[str, tuple[str, str]] = {}
    content_lines: list[str] = []
    fence: str | None = None
    in_layout = False

    for line in load_file.splitlines():
        stripped = line.strip()
        fence_match = _rule("converters.markdown_specials", "FENCE_START").match(line)
        if fence_match:
            marker = fence_match.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
        if fence is None and stripped.startswith(":::"):
            in_layout = not in_layout
        definition = (
            None
            if fence or in_layout
            else _rule(
                "converters.markdown_specials", "REFERENCE_DEFINITION"
            ).fullmatch(line)
        )
        if definition:
            key = " ".join(definition.group(1).split()).casefold()
            url = definition.group(2).removeprefix("<").removesuffix(">")
            references.setdefault(key, (url, definition.group(3) or ""))
            content_lines.append("")
        else:
            content_lines.append(line)

    prepared_lines: list[str] = []
    fence = None
    in_layout = False
    for line in content_lines:
        fence_match = _rule("converters.markdown_specials", "FENCE_START").match(line)
        if fence_match:
            marker = fence_match.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            prepared_lines.append(line)
            continue
        if fence is None and line.strip().startswith(":::"):
            in_layout = not in_layout
        if fence or in_layout:
            prepared_lines.append(line)
            continue
        parts = _rule("converters.markdown_specials", "REFERENCE_CODE").split(line)
        for index in range(0, len(parts), 2):
            parts[index] = _rule("converters.markdown_specials", "REFERENCE_LINK").sub(
                lambda match: _expand_reference(match, references), parts[index]
            )
        prepared_lines.append("".join(parts))
    return "\n".join(prepared_lines)


def _expand_reference(
    match: re.Match[str], references: dict[str, tuple[str, str]]
) -> str:
    label = match.group(1)
    key = " ".join((match.group(2) or label).split()).casefold()
    target = references.get(key)
    if target is None:
        return match.group(0)
    url, title = target
    title_part = (
        _template("markdown_source", "link_title", title=title) if title else ""
    )
    return _template(
        "markdown_source", "link", label=label, url=url, title_part=title_part
    )


def render_special_paragraph(text: str) -> str | None:
    """単独行として扱う独自記法をWordPressブロックへ変換します。"""
    single_code = cast(
        re.Pattern[str], markdown_rules.MARKDOWN_CODE_RULE["single_line_pattern"]
    ).fullmatch(text)
    if single_code:
        return create_code_block(single_code.group(1))

    spacer = cast(
        re.Pattern[str], markdown_rules.MARKDOWN_SPACER_RULE["pattern"]
    ).fullmatch(text)
    if spacer:
        height = int(
            spacer.group(1) or markdown_rules.MARKDOWN_SPACER_RULE["default_height"]
        )
        converter = cast(
            Callable[[int], str], markdown_rules.MARKDOWN_SPACER_RULE["converter"]
        )
        return converter(height)

    if cast(
        re.Pattern[str], markdown_rules.MARKDOWN_SHORTCODE_RULE["pattern"]
    ).fullmatch(text):
        converter = cast(
            Callable[[str], str], markdown_rules.MARKDOWN_SHORTCODE_RULE["converter"]
        )
        return converter(text)

    image = cast(
        re.Pattern[str], markdown_rules.MARKDOWN_IMAGE_RULE["pattern"]
    ).fullmatch(text)
    if image and _safe_image_url(image.group(2)):
        converter = cast(
            Callable[[str, str], str], markdown_rules.MARKDOWN_IMAGE_RULE["converter"]
        )
        return converter(image.group(2), image.group(1))

    if cast(re.Pattern[str], markdown_rules.MARKDOWN_EMBED_RULE["pattern"]).fullmatch(
        text
    ):
        provider = _find_embed_provider(text)
        if provider:
            converter = cast(
                Callable[..., str], markdown_rules.MARKDOWN_EMBED_RULE["converter"]
            )
            return converter(
                text,
                provider["providerNameSlug"],
                embed_type=provider["type"],
                responsive=provider["responsive"],
                aspect=provider["aspect"],
            )
        direct = _direct_url_block(text)
        if direct:
            return direct
    return None


def _safe_image_url(url: str) -> bool:
    if url.lower().startswith(("https://", "http://")):
        return True
    return not url.startswith(("#", "//", "\\")) and bool(
        url and ":" not in url.split("/", 1)[0]
    )


def _find_embed_provider(url: str) -> dict[str, str | bool | None] | None:
    lower_url = url.lower()
    for compare_text, provider in html_rules.EMBED_PROVIDER_RULES.items():
        if compare_text in lower_url:
            return provider
    return None


def _direct_url_block(url: str) -> str | None:
    lower_url = url.lower().split("?", 1)[0].split("#", 1)[0]
    for rule in html_rules.DIRECT_URL_RULES.values():
        extensions = cast(list[str], rule["extensions"])
        if any(lower_url.endswith(extension) for extension in extensions):
            converter = cast(Callable[[str], str], rule["converter"])
            return converter(url)
    return None


def render_legacy_line_break(text: str) -> str:
    """wp-conv固有の二重バックスラッシュ改行を保持します。"""
    return create_paragraph_block(
        text,
        line_break_html=_template(
            "converters.markdown_specials", "render_legacy_line_break"
        ),
        convert_inline_code=True,
    )


def __getattr__(name: str) -> Any:
    """JSONの変換辞書を読み込みます。"""
    return _rule("converters.markdown_specials", name)
