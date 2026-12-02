"""MarkdownをWordPress Gutenberg向けHTMLへ変換します。"""
#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from typing import Literal, cast

from blocks.anchor import is_valid_anchor, split_anchor_suffix
from blocks.html_block import create_html_block
from blocks.inline import format_inline_text, has_inline_anchor, has_inline_image
from blocks.list_block import create_list_block, normalize_adjacent_list_blocks
from blocks.paragraph import create_paragraph_block
from converters.markdown_layout_converter import convert_markdown_layout_to_gutenberg
from converters.markdown_role_markers import expand_role_markers
from dictionaries.html_dict import DIRECT_URL_RULES, EMBED_PROVIDER_RULES
from dictionaries.markdown_dict import (
    MARKDOWN_CODE_RULE,
    MARKDOWN_EMBED_RULE,
    MARKDOWN_HEADING_RULE,
    MARKDOWN_IMAGE_RULE,
    MARKDOWN_LIST_RULES,
    MARKDOWN_QUOTE_RULE,
    MARKDOWN_SEPARATOR_RULE,
    MARKDOWN_SHORTCODE_RULE,
    MARKDOWN_SPACER_RULE,
    MARKDOWN_TABLE_RULE,
)

MarkdownBlockType = Literal[
    "paragraph",
    "heading",
    "code",
    "list",
    "quote",
    "table",
    "spacer",
    "separator",
    "shortcode",
    "image",
    "embed",
    "direct_url",
    "layout",
    "toc",
]

REFERENCE_DEFINITION_PATTERN = re.compile(
    r'^\s{0,3}\[([^\]\n]+)\]:\s*(<[^>\n]+>|\S+)(?:\s+"([^"\n]*)")?\s*$'
)
REFERENCE_LINK_PATTERN = re.compile(r"(?<!!)\[([^\]\n]+)\]\[([^\]\n]*)\]")
REFERENCE_CODE_PATTERN = re.compile(r"(`+[^`\n]*`+)")
FENCE_START_PATTERN = re.compile(r"^\s*(`{3,}|~{3,})")


@dataclass(frozen=True)
class MarkdownBlock:
    """Markdownを行単位で解析した中間ブロックです。"""

    block_type: MarkdownBlockType
    lines: list[str]
    text: str = ""
    level: int = 0
    ordered: bool = False
    layout_name: str = ""
    anchor: str | None = None


def convert_markdown_to_gutenberg(load_file: str) -> str:
    """MarkdownをWordPress Gutenberg向けHTMLに変換します。"""
    prepared_file = expand_role_markers(_prepare_reference_links(load_file))
    return render_markdown_blocks_to_wordpress(parse_markdown_blocks(prepared_file))


def _prepare_reference_links(load_file: str) -> str:
    """コードを除き、参照定義を収集してインラインリンクに展開します。"""
    references: dict[str, tuple[str, str]] = {}
    content_lines: list[str] = []
    fence: str | None = None
    in_layout = False

    for line in load_file.splitlines():
        stripped = line.strip()
        fence_match = FENCE_START_PATTERN.match(line)
        if fence_match:
            marker = fence_match.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
        if fence is None and stripped.startswith(":::"):
            in_layout = not in_layout
        definition = None if fence or in_layout else REFERENCE_DEFINITION_PATTERN.fullmatch(line)
        if definition:
            key = _normalize_reference_label(definition.group(1))
            url = definition.group(2).removeprefix("<").removesuffix(">")
            references.setdefault(key, (url, definition.group(3) or ""))
            content_lines.append("")
        else:
            content_lines.append(line)

    prepared_lines: list[str] = []
    fence = None
    in_layout = False
    for line in content_lines:
        fence_match = FENCE_START_PATTERN.match(line)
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
        parts = REFERENCE_CODE_PATTERN.split(line)
        for index in range(0, len(parts), 2):
            parts[index] = REFERENCE_LINK_PATTERN.sub(
                lambda match: _expand_reference_link(match, references), parts[index]
            )
        prepared_lines.append("".join(parts))
    return "\n".join(prepared_lines)


def _normalize_reference_label(label: str) -> str:
    return " ".join(label.split()).casefold()


def _expand_reference_link(
    match: re.Match[str], references: dict[str, tuple[str, str]]
) -> str:
    label = match.group(1)
    key = _normalize_reference_label(match.group(2) or label)
    target = references.get(key)
    if target is None:
        return match.group(0)
    url, title = target
    title_part = f' "{title}"' if title else ""
    return f"[{label}]({url}{title_part})"


def parse_markdown_blocks(load_file: str) -> list[MarkdownBlock]:
    """MarkdownをWordPress変換前のブロック構造へ分解します。"""
    blocks: list[MarkdownBlock] = []
    paragraph_lines: list[str] = []
    list_items: list[str] = []
    list_ordered = False
    quote_lines: list[str] = []
    table_lines: list[str] = []
    code_lines: list[str] = []
    layout_lines: list[str] = []
    layout_name = ""
    in_code_block = False
    in_layout_block = False
    open_fence: str | None = None

    for line in load_file.splitlines():
        stripped_line = line.strip()

        if stripped_line.startswith(":::") and not in_code_block:
            if in_layout_block:
                blocks.append(MarkdownBlock("layout", layout_lines[:], layout_name=layout_name))
                layout_lines = []
                layout_name = ""
                in_layout_block = False
            else:
                _flush_pending_blocks(
                    blocks,
                    paragraph_lines,
                    list_items,
                    list_ordered,
                    quote_lines,
                    table_lines,
                )
                list_ordered = False
                layout_name = stripped_line.removeprefix(":::").strip()
                in_layout_block = bool(layout_name)
            continue

        if in_layout_block:
            layout_lines.append(line)
            continue

        if in_code_block:
            fence_match = FENCE_START_PATTERN.match(line)
            if (
                fence_match
                and open_fence
                and fence_match.group(1)[0] == open_fence[0]
                and len(fence_match.group(1)) >= len(open_fence)
                and not stripped_line[len(fence_match.group(1)):].strip()
            ):
                blocks.append(MarkdownBlock("code", code_lines[:]))
                code_lines = []
                in_code_block = False
                open_fence = None
                continue
            code_lines.append(line)
            continue

        fence_match = FENCE_START_PATTERN.match(line)
        if fence_match:
            _flush_pending_blocks(
                blocks,
                paragraph_lines,
                list_items,
                list_ordered,
                quote_lines,
                table_lines,
            )
            list_ordered = False
            in_code_block = True
            open_fence = fence_match.group(1)
            continue

        single_code_block = _match_single_code_block(stripped_line)
        if single_code_block is not None:
            _flush_pending_blocks(
                blocks,
                paragraph_lines,
                list_items,
                list_ordered,
                quote_lines,
                table_lines,
            )
            list_ordered = False
            blocks.append(MarkdownBlock("code", [single_code_block]))
            continue

        if not stripped_line:
            _flush_pending_blocks(
                blocks,
                paragraph_lines,
                list_items,
                list_ordered,
                quote_lines,
                table_lines,
            )
            list_ordered = False
            continue

        if _is_table_row(stripped_line):
            _flush_paragraph_blocks(blocks, paragraph_lines)
            _flush_list_blocks(blocks, list_items, list_ordered)
            list_ordered = False
            _flush_quote_blocks(blocks, quote_lines)
            table_lines.append(stripped_line)
            continue

        block = _create_standalone_block(stripped_line)
        if block is not None:
            _flush_pending_blocks(
                blocks,
                paragraph_lines,
                list_items,
                list_ordered,
                quote_lines,
                table_lines,
            )
            list_ordered = False
            blocks.append(block)
            continue

        quote_text = _match_quote(line)
        if quote_text is not None:
            _flush_paragraph_blocks(blocks, paragraph_lines)
            _flush_list_blocks(blocks, list_items, list_ordered)
            list_ordered = False
            _flush_table_blocks(blocks, table_lines, paragraph_lines)
            _flush_paragraph_blocks(blocks, paragraph_lines)
            quote_lines.append(quote_text)
            continue

        list_match = _match_list_item(line)
        if list_match is not None:
            _, current_ordered = list_match
            item_indent = _list_indent(line)
            _flush_paragraph_blocks(blocks, paragraph_lines)
            _flush_quote_blocks(blocks, quote_lines)
            _flush_table_blocks(blocks, table_lines, paragraph_lines)
            _flush_paragraph_blocks(blocks, paragraph_lines)
            if (
                list_items
                and list_ordered != current_ordered
                and item_indent <= _list_indent(list_items[0])
            ):
                _flush_list_blocks(blocks, list_items, list_ordered)

            if not list_items:
                list_ordered = current_ordered
            list_items.append(line)
            continue

        _flush_list_blocks(blocks, list_items, list_ordered)
        list_ordered = False
        _flush_quote_blocks(blocks, quote_lines)
        _flush_table_blocks(blocks, table_lines, paragraph_lines)
        paragraph_lines.append(stripped_line)

    if in_code_block:
        blocks.append(MarkdownBlock("code", code_lines[:]))

    if in_layout_block:
        blocks.append(MarkdownBlock("layout", layout_lines[:], layout_name=layout_name))

    _flush_pending_blocks(
        blocks,
        paragraph_lines,
        list_items,
        list_ordered,
        quote_lines,
        table_lines,
    )
    return blocks


def render_markdown_blocks_to_wordpress(markdown_blocks: list[MarkdownBlock]) -> str:
    """Markdown中間ブロックをWordPress Gutenberg HTMLへ描画します。"""
    markdown_blocks = _prepare_toc_blocks(markdown_blocks)
    rendered_blocks = [_render_markdown_block(block) for block in markdown_blocks]
    return _normalize_rendered_markdown_html(rendered_blocks)


def _prepare_toc_blocks(markdown_blocks: list[MarkdownBlock]) -> list[MarkdownBlock]:
    """目次より後の見出しに一意なIDを付け、目次のリンクを組み立てます。"""
    toc_indexes = [index for index, block in enumerate(markdown_blocks) if block.block_type == "toc"]
    if not toc_indexes:
        return markdown_blocks

    used_anchors = {
        match.group(1)
        for block in markdown_blocks
        for line in [block.text, *block.lines]
        for match in re.finditer(r"\{#([^\s{}#]+)\}", line)
        if is_valid_anchor(match.group(1))
    }
    prepared = markdown_blocks[:]
    toc_items: list[str] = []
    sequence = 1
    for index in range(toc_indexes[0] + 1, len(prepared)):
        block = prepared[index]
        if block.block_type != "heading":
            continue
        heading_text, explicit_anchor = split_anchor_suffix(block.text)
        if explicit_anchor:
            anchor = explicit_anchor
        else:
            while f"section-{sequence}" in used_anchors:
                sequence += 1
            anchor = f"section-{sequence}"
            used_anchors.add(anchor)
            sequence += 1
        prepared[index] = replace(block, anchor=anchor)
        toc_items.append(f"[{heading_text}](#{anchor})")

    for index in toc_indexes:
        prepared[index] = replace(prepared[index], lines=toc_items)
    return prepared


def _normalize_rendered_markdown_html(rendered_blocks: list[str]) -> str:
    """変換後HTMLの隣接paragraphを、指定の完全一致置換で整えます。"""
    plain_start = "<!-- wp:paragraph -->\n<p>"
    plain_end = "</p>\n<!-- /wp:paragraph -->"
    merged_blocks: list[str] = []
    for block in rendered_blocks:
        if not block:
            continue
        if (
            merged_blocks
            and merged_blocks[-1].startswith(plain_start)
            and merged_blocks[-1].endswith(plain_end)
            and block.startswith(plain_start)
            and block.endswith(plain_end)
        ):
            previous = merged_blocks.pop()
            merged_blocks.append(
                previous.removesuffix(plain_end)
                + "<br><br>\n"
                + block.removeprefix(plain_start)
            )
        else:
            merged_blocks.append(block)
    return normalize_adjacent_list_blocks("\n\n".join(merged_blocks))


# pylint: disable-next=too-many-return-statements
def _render_markdown_block(block: MarkdownBlock) -> str:
    if block.block_type == "paragraph":
        paragraph_text, anchor = split_anchor_suffix(_build_paragraph_text(block.lines))
        if has_inline_anchor(paragraph_text) or has_inline_image(paragraph_text):
            safe_text = format_inline_text(
                paragraph_text,
                line_break_html="<br><br>",
                convert_inline_code=True,
                convert_inline_anchor=True,
                convert_inline_image=True,
            )
            anchor_attribute = f' id="{anchor}"' if anchor else ""
            return create_html_block(f"<p{anchor_attribute}>{safe_text}</p>")
        return create_paragraph_block(
            paragraph_text,
            line_break_html="<br><br>",
            convert_inline_code=True,
            anchor=anchor,
        )
    if block.block_type == "heading":
        heading_converter = cast(Callable[..., str], MARKDOWN_HEADING_RULE["converter"])
        heading_text, anchor = split_anchor_suffix(block.text)
        return heading_converter(
            heading_text, block.level, convert_inline_code=True, anchor=block.anchor or anchor
        )
    if block.block_type == "toc":
        return create_list_block(block.lines, convert_inline_code=True) if block.lines else ""
    if block.block_type == "code":
        code_converter = cast(Callable[[str], str], MARKDOWN_CODE_RULE["converter"])
        return code_converter("\n".join(block.lines))
    if block.block_type == "list":
        return _render_list_block(block.lines, block.ordered)
    if block.block_type == "quote":
        quote_converter = cast(Callable[..., str], MARKDOWN_QUOTE_RULE["converter"])
        return quote_converter(" ".join(block.lines), convert_inline_code=True)
    if block.block_type == "table":
        return _render_table_block(block.lines)
    if block.block_type == "spacer":
        spacer_converter = cast(Callable[[int], str], MARKDOWN_SPACER_RULE["converter"])
        return spacer_converter(int(block.text))
    if block.block_type == "separator":
        separator_converter = cast(Callable[[], str], MARKDOWN_SEPARATOR_RULE["converter"])
        return separator_converter()
    if block.block_type == "shortcode":
        shortcode_converter = cast(Callable[[str], str], MARKDOWN_SHORTCODE_RULE["converter"])
        return shortcode_converter(block.text)
    if block.block_type == "image":
        image_converter = cast(Callable[[str, str], str], MARKDOWN_IMAGE_RULE["converter"])
        return image_converter(block.lines[0], block.text)
    if block.block_type == "embed":
        return _render_embed_block(block.text)
    if block.block_type == "direct_url":
        return _create_direct_url_block(block.text) or ""
    if block.block_type == "layout":
        if block.layout_name.strip().lower() == "html":
            return create_html_block("\n".join(block.lines))
        return convert_markdown_layout_to_gutenberg(block.layout_name, block.lines)
    return ""


def _render_embed_block(url: str) -> str:
    provider_info = _find_embed_provider(url)
    if provider_info is None:
        return ""

    embed_converter = cast(Callable[..., str], MARKDOWN_EMBED_RULE["converter"])
    return embed_converter(
        url,
        provider_info["providerNameSlug"],
        embed_type=provider_info["type"],
        responsive=provider_info["responsive"],
        aspect=provider_info["aspect"],
    )


# pylint: disable-next=too-many-arguments,too-many-positional-arguments
def _flush_pending_blocks(
    blocks: list[MarkdownBlock],
    paragraph_lines: list[str],
    list_items: list[str],
    list_ordered: bool,
    quote_lines: list[str],
    table_lines: list[str],
) -> None:
    _flush_table_blocks(blocks, table_lines, paragraph_lines)
    _flush_paragraph_blocks(blocks, paragraph_lines)
    _flush_list_blocks(blocks, list_items, list_ordered)
    _flush_quote_blocks(blocks, quote_lines)


def _flush_paragraph_blocks(blocks: list[MarkdownBlock], paragraph_lines: list[str]) -> None:
    if paragraph_lines:
        blocks.append(MarkdownBlock("paragraph", paragraph_lines[:]))
        paragraph_lines.clear()


def _flush_list_blocks(
    blocks: list[MarkdownBlock],
    list_items: list[str],
    ordered: bool,
) -> None:
    if list_items:
        blocks.append(MarkdownBlock("list", list_items[:], ordered=ordered))
        list_items.clear()


def _flush_quote_blocks(blocks: list[MarkdownBlock], quote_lines: list[str]) -> None:
    if quote_lines:
        blocks.append(MarkdownBlock("quote", quote_lines[:]))
        quote_lines.clear()


def _flush_table_blocks(
    blocks: list[MarkdownBlock],
    table_lines: list[str],
    paragraph_lines: list[str],
) -> None:
    if not table_lines:
        return

    separator_pattern = cast(re.Pattern[str], MARKDOWN_TABLE_RULE["separator_pattern"])
    if len(table_lines) < 2 or not separator_pattern.match(table_lines[1]):
        paragraph_lines.extend(table_lines)
        table_lines.clear()
        return

    blocks.append(MarkdownBlock("table", table_lines[:]))
    table_lines.clear()


def _create_standalone_block(stripped_line: str) -> MarkdownBlock | None:
    for block_factory in (
        _create_toc_block,
        _create_heading_block,
        _create_spacer_block,
        _create_separator_block,
        _create_shortcode_block,
        _create_image_block,
        _create_embed_block,
        _create_direct_url_markdown_block,
    ):
        block = block_factory(stripped_line)
        if block is not None:
            return block
    return None


def _create_toc_block(stripped_line: str) -> MarkdownBlock | None:
    if stripped_line.lower() == "[wpconv-toc]":
        return MarkdownBlock("toc", [])
    return None


def _create_heading_block(stripped_line: str) -> MarkdownBlock | None:
    heading_pattern = cast(re.Pattern[str], MARKDOWN_HEADING_RULE["pattern"])
    heading_match = heading_pattern.match(stripped_line)
    if heading_match is None:
        return None

    return MarkdownBlock(
        "heading",
        [],
        text=heading_match.group(2),
        level=len(heading_match.group(1)),
    )


def _create_spacer_block(stripped_line: str) -> MarkdownBlock | None:
    spacer_pattern = cast(re.Pattern[str], MARKDOWN_SPACER_RULE["pattern"])
    spacer_match = spacer_pattern.match(stripped_line)
    if spacer_match is None:
        return None

    default_height = cast(int, MARKDOWN_SPACER_RULE["default_height"])
    return MarkdownBlock("spacer", [], text=str(int(spacer_match.group(1) or default_height)))


def _create_separator_block(stripped_line: str) -> MarkdownBlock | None:
    if _matches_rule(stripped_line, MARKDOWN_SEPARATOR_RULE):
        return MarkdownBlock("separator", [], text=stripped_line)
    return None


def _create_shortcode_block(stripped_line: str) -> MarkdownBlock | None:
    if _matches_rule(stripped_line, MARKDOWN_SHORTCODE_RULE):
        return MarkdownBlock("shortcode", [], text=stripped_line)
    return None


def _create_image_block(stripped_line: str) -> MarkdownBlock | None:
    image_pattern = cast(re.Pattern[str], MARKDOWN_IMAGE_RULE["pattern"])
    image_match = image_pattern.match(stripped_line)
    if image_match is None or not _is_safe_image_url(image_match.group(2)):
        return None

    return MarkdownBlock("image", [image_match.group(2)], text=image_match.group(1))


def _is_safe_image_url(url: str) -> bool:
    lower_url = url.lower()
    if lower_url.startswith(("https://", "http://")):
        return True
    if url.startswith(("#", "//", "\\")):
        return False
    return bool(url and ":" not in url.split("/", 1)[0])


def _create_embed_block(stripped_line: str) -> MarkdownBlock | None:
    embed_pattern = cast(re.Pattern[str], MARKDOWN_EMBED_RULE["pattern"])
    if _find_embed_provider(stripped_line) and embed_pattern.match(stripped_line):
        return MarkdownBlock("embed", [], text=stripped_line)
    return None


def _create_direct_url_markdown_block(stripped_line: str) -> MarkdownBlock | None:
    embed_pattern = cast(re.Pattern[str], MARKDOWN_EMBED_RULE["pattern"])
    if _create_direct_url_block(stripped_line) and embed_pattern.match(stripped_line):
        return MarkdownBlock("direct_url", [], text=stripped_line)
    return None


def _matches_rule(stripped_line: str, rule: Mapping[str, object]) -> bool:
    pattern = cast(re.Pattern[str], rule["pattern"])
    return bool(pattern.match(stripped_line))


def _match_single_code_block(stripped_line: str) -> str | None:
    single_code_pattern = cast(re.Pattern[str], MARKDOWN_CODE_RULE["single_line_pattern"])
    single_code_match = single_code_pattern.match(stripped_line)
    if single_code_match is None:
        return None

    return single_code_match.group(1)


def _match_quote(line: str) -> str | None:
    quote_pattern = cast(re.Pattern[str], MARKDOWN_QUOTE_RULE["pattern"])
    quote_match = quote_pattern.match(line)
    if quote_match is None:
        return None

    return quote_match.group(1).strip()


def _match_list_item(line: str) -> tuple[str, bool] | None:
    unordered_rule = MARKDOWN_LIST_RULES["unordered"]
    ordered_rule = MARKDOWN_LIST_RULES["ordered"]
    unordered_pattern = cast(re.Pattern[str], unordered_rule["pattern"])
    ordered_pattern = cast(re.Pattern[str], ordered_rule["pattern"])
    unordered_match = unordered_pattern.match(line)
    ordered_match = ordered_pattern.match(line)

    if ordered_match is not None:
        return ordered_match.group(1), True
    if unordered_match is not None:
        return unordered_match.group(1), False
    return None


def _is_table_row(stripped_line: str) -> bool:
    table_row_pattern = cast(re.Pattern[str], MARKDOWN_TABLE_RULE["row_pattern"])
    return bool(table_row_pattern.match(stripped_line))


def _render_list_block(list_items: list[str], ordered: bool) -> str:
    parsed_items = [
        (_list_indent(line), _match_list_item(line))
        for line in list_items
    ]
    items = [
        (indent, match[1], match[0])
        for indent, match in parsed_items
        if match is not None
    ]
    if items and any(indent > items[0][0] for indent, _, _ in items):
        nested_html, _ = _render_nested_list_html(items, 0, items[0][0])
        return create_html_block(nested_html)

    list_rule: dict[str, str | re.Pattern[str] | Callable[..., object] | bool] = (
        MARKDOWN_LIST_RULES["ordered"] if ordered else MARKDOWN_LIST_RULES["unordered"]
    )
    list_converter = cast(Callable[..., str], list_rule["converter"])
    return list_converter(
        [text for _, _, text in items],
        ordered=cast(bool, list_rule["ordered"]),
        use_html_block=cast(bool, list_rule["use_html_block"]),
        convert_inline_code=True,
    )


def _list_indent(line: str) -> int:
    return len(line.expandtabs(4)) - len(line.expandtabs(4).lstrip(" "))


def _render_nested_list_html(
    items: list[tuple[int, bool, str]], index: int, indent: int,
) -> tuple[str, int]:
    """字下げと番号付き/箇条書きの切替から入れ子HTMLを作ります。"""
    parts: list[str] = []
    while index < len(items) and items[index][0] == indent:
        ordered = items[index][1]
        tag = "ol" if ordered else "ul"
        parts.append(f"<{tag}>")
        while index < len(items) and items[index][0] == indent and items[index][1] == ordered:
            content = format_inline_text(items[index][2], convert_inline_code=True)
            parts.append(f"<li>{content}")
            index += 1
            if index < len(items) and items[index][0] > indent:
                child, index = _render_nested_list_html(items, index, items[index][0])
                parts.append(child)
            parts.append("</li>")
        parts.append(f"</{tag}>")
    return "".join(parts), index


def _render_table_block(table_lines: list[str]) -> str:
    headers = _split_table_row(table_lines[0])
    separators = _split_table_row(table_lines[1])
    alignments = [_table_column_alignment(cell) for cell in separators]
    rows = [_split_table_row(row) for row in table_lines[2:]]
    table_converter = cast(Callable[..., str], MARKDOWN_TABLE_RULE["converter"])
    return table_converter(headers, rows, convert_inline_code=True, alignments=alignments)


def _table_column_alignment(separator: str) -> str | None:
    if re.fullmatch(r":-{3,}:", separator):
        return "center"
    if re.fullmatch(r":-{3,}", separator):
        return "left"
    if re.fullmatch(r"-{3,}:", separator):
        return "right"
    return None


def _build_paragraph_text(paragraph_lines: list[str]) -> str:
    paragraph_groups: list[list[str]] = [[]]

    for line in paragraph_lines:
        if line:
            paragraph_groups[-1].append(line)
        elif paragraph_groups[-1]:
            paragraph_groups.append([])

    joined_groups = [
        "\n".join(paragraph_group)
        for paragraph_group in paragraph_groups
        if paragraph_group
    ]
    return "\n\n".join(joined_groups)


def _split_table_row(row: str) -> list[str]:
    row_text = row.strip().strip("|")
    cells: list[str] = []
    current: list[str] = []
    index = 0
    while index < len(row_text):
        if row_text[index:index + 2] == r"\|":
            current.append("|")
            index += 2
            continue
        if row_text[index] == "|":
            cells.append("".join(current).strip())
            current = []
        else:
            current.append(row_text[index])
        index += 1
    cells.append("".join(current).strip())
    return cells


def _find_embed_provider(url: str) -> dict[str, str | bool | None] | None:
    lower_url = url.lower()

    for compare_text, provider_info in EMBED_PROVIDER_RULES.items():
        if compare_text in lower_url:
            return provider_info

    return None


def _create_direct_url_block(url: str) -> str | None:
    lower_url = url.lower().split("?", 1)[0].split("#", 1)[0]

    for rule in DIRECT_URL_RULES.values():
        extensions = cast(list[str], rule["extensions"])
        if any(lower_url.endswith(file_extension) for file_extension in extensions):
            direct_url_converter = cast(Callable[[str], str], rule["converter"])
            return direct_url_converter(url)

    return None
