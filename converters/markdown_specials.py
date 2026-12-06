"""Markdown標準外のWordPress記法と囲み枠用の参照リンクを扱います。"""
from __future__ import annotations

import re
from collections.abc import Callable
from typing import cast

from blocks.code import create_code_block
from blocks.paragraph import create_paragraph_block
from dictionaries.html_dict import DIRECT_URL_RULES, EMBED_PROVIDER_RULES
from dictionaries.markdown_dict import (
    MARKDOWN_CODE_RULE,
    MARKDOWN_EMBED_RULE,
    MARKDOWN_IMAGE_RULE,
    MARKDOWN_SHORTCODE_RULE,
    MARKDOWN_SPACER_RULE,
)

REFERENCE_DEFINITION = re.compile(
    r'^\s{0,3}\[([^\]\n]+)\]:\s*(<[^>\n]+>|\S+)(?:\s+"([^"\n]*)")?\s*$'
)
REFERENCE_LINK = re.compile(r"(?<!!)\[([^\]\n]+)\]\[([^\]\n]*)\]")
REFERENCE_CODE = re.compile(r"(`+[^`\n]*`+)")
FENCE_START = re.compile(r"^\s*(`{3,}|~{3,})")


def prepare_reference_links(load_file: str) -> str:
    """独自の囲み枠本文でも参照リンクを使えるよう事前に展開します。"""
    references: dict[str, tuple[str, str]] = {}
    content_lines: list[str] = []
    fence: str | None = None
    in_layout = False

    for line in load_file.splitlines():
        stripped = line.strip()
        fence_match = FENCE_START.match(line)
        if fence_match:
            marker = fence_match.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
        if fence is None and stripped.startswith(":::"):
            in_layout = not in_layout
        definition = None if fence or in_layout else REFERENCE_DEFINITION.fullmatch(line)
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
        fence_match = FENCE_START.match(line)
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
        parts = REFERENCE_CODE.split(line)
        for index in range(0, len(parts), 2):
            parts[index] = REFERENCE_LINK.sub(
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
    title_part = f' "{title}"' if title else ""
    return f"[{label}]({url}{title_part})"


def render_special_paragraph(text: str) -> str | None:
    """単独行として扱う独自記法をWordPressブロックへ変換します。"""
    single_code = cast(re.Pattern[str], MARKDOWN_CODE_RULE["single_line_pattern"]).fullmatch(text)
    if single_code:
        return create_code_block(single_code.group(1))

    spacer = cast(re.Pattern[str], MARKDOWN_SPACER_RULE["pattern"]).fullmatch(text)
    if spacer:
        height = int(spacer.group(1) or MARKDOWN_SPACER_RULE["default_height"])
        converter = cast(Callable[[int], str], MARKDOWN_SPACER_RULE["converter"])
        return converter(height)

    if cast(re.Pattern[str], MARKDOWN_SHORTCODE_RULE["pattern"]).fullmatch(text):
        converter = cast(Callable[[str], str], MARKDOWN_SHORTCODE_RULE["converter"])
        return converter(text)

    image = cast(re.Pattern[str], MARKDOWN_IMAGE_RULE["pattern"]).fullmatch(text)
    if image and _safe_image_url(image.group(2)):
        converter = cast(Callable[[str, str], str], MARKDOWN_IMAGE_RULE["converter"])
        return converter(image.group(2), image.group(1))

    if cast(re.Pattern[str], MARKDOWN_EMBED_RULE["pattern"]).fullmatch(text):
        provider = _find_embed_provider(text)
        if provider:
            converter = cast(Callable[..., str], MARKDOWN_EMBED_RULE["converter"])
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
    for compare_text, provider in EMBED_PROVIDER_RULES.items():
        if compare_text in lower_url:
            return provider
    return None


def _direct_url_block(url: str) -> str | None:
    lower_url = url.lower().split("?", 1)[0].split("#", 1)[0]
    for rule in DIRECT_URL_RULES.values():
        extensions = cast(list[str], rule["extensions"])
        if any(lower_url.endswith(extension) for extension in extensions):
            converter = cast(Callable[[str], str], rule["converter"])
            return converter(url)
    return None


def render_legacy_line_break(text: str) -> str:
    """wp-conv固有の二重バックスラッシュ改行を保持します。"""
    return create_paragraph_block(text, line_break_html="<br><br>", convert_inline_code=True)
