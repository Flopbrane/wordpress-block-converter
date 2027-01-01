"""markdown-it-pyの解析結果をWordPressブロックへ変換します。"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
from html import escape
from typing import Any, cast
from urllib.parse import unquote

from markdown_it import MarkdownIt
from markdown_it.token import Token

import dictionaries.markdown_dict as markdown_rules
from blocks.anchor import is_valid_anchor, split_anchor_suffix
from blocks.code import (
    create_code_block,
    create_framed_code_block,
    create_framed_code_html,
)
from blocks.html_block import create_html_block
from blocks.inline import format_inline_text, has_inline_anchor, has_inline_image
from blocks.list_block import create_list_block, normalize_adjacent_list_blocks
from blocks.readable_html import format_generated_breaks
from blocks.visual_security import visual_options
from converters.markdown_layout_converter import convert_markdown_layout_to_gutenberg
from converters.markdown_renderer import EditableMarkdownRenderer
from converters.markdown_role_markers import RoleMarkerError, expand_role_markers
from converters.markdown_specials import (
    prepare_reference_links,
    render_legacy_line_break,
    render_special_paragraph,
)
from dictionaries.rule_loader import get_rule as _rule
from dictionaries.rule_loader import render_template as _template
from marker_style_spec import MarkerStyleError, parse_marker


@dataclass(frozen=True)
class ParsedBlock:
    """WordPress独自ブロックとMarkdownトークンを合わせた単位です。"""

    kind: str
    tokens: list[Token]
    text: str = ""
    lines: list[str] | None = None
    layout_name: str = ""
    anchor: str | None = None
    styles: dict[str, str] | None = None


def convert_with_markdown_it(load_file: str) -> str:
    """標準構文をライブラリ、独自構文をwp-convで処理します。"""
    prepared = expand_role_markers(prepare_reference_links(load_file))
    prepared, styled_tables = _protect_styled_tables(prepared)
    prepared = _separate_table_from_plain_text(prepared)
    source, layouts = _protect_layouts(prepared)
    layouts.update(styled_tables)
    md = MarkdownIt(
        "commonmark",
        {"html": False, "breaks": True, "typographer": False},
        renderer_cls=EditableMarkdownRenderer,
    ).enable(["table", "strikethrough"])
    md.add_render_rule("fence", _render_nested_fence)
    env: dict[str, Any] = {}
    blocks = _collect_blocks(md.parse(source, env), layouts)
    blocks = _prepare_toc(blocks)
    rendered = [_render_block(block, md, env) for block in blocks]
    diagram_scripts: dict[str, None] = {}
    visual_count = 0
    allow_external_scripts = visual_options()["allow_external_scripts"]
    for visual in _rule("blocks.code", "VISUAL_FENCES").values():
        opening = _template("blocks.code", visual["open"])
        visual_count += sum(block.count(opening) for block in rendered)
        if visual_count > 20:
            raise ValueError("図形コードは1文書20個以内にしてください。")
        if visual["script"] != "svg_script" and not allow_external_scripts:
            continue
        if any(opening in block for block in rendered):
            diagram_scripts[visual["script"]] = None
    return _normalize_output(
        rendered
        + [
            create_html_block(_template("blocks.code", name))
            for name in diagram_scripts
        ]
    )


def _protect_styled_tables(load_file: str) -> tuple[str, dict[str, ParsedBlock]]:
    """指定された表一つをMarkdown解析から保護し、指定を表に結び付けます。"""
    lines = load_file.splitlines()
    output: list[str] = []
    tables: dict[str, ParsedBlock] = {}
    fence: str | None = None
    fence_pattern = _rule("converters.markdown_role_markers", "FENCE_PATTERN")
    row = _rule("converters.markdown_it_converter", "TABLE_BOUNDARY_ROW")
    divider = _rule("converters.markdown_it_converter", "TABLE_BOUNDARY_DIVIDER")
    in_layout = False
    index = 0
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        fence_match = fence_pattern.match(line)
        if fence is not None:
            output.append(line)
            if (
                fence_match
                and fence_match.group(1)[0] == fence[0]
                and len(fence_match.group(1)) >= len(fence)
                and not stripped[len(fence_match.group(1)) :].strip()
            ):
                fence = None
            index += 1
            continue
        if fence_match:
            fence = fence_match.group(1)
            output.append(line)
            index += 1
            continue
        if stripped.startswith(":::"):
            in_layout = not in_layout
        if in_layout or not stripped.startswith("@@@TABLE"):
            output.append(line)
            index += 1
            continue
        try:
            parsed = parse_marker(stripped)
        except MarkerStyleError as error:
            raise RoleMarkerError(index + 1, str(error)) from error
        if parsed is None or parsed[0] != "TABLE":
            output.append(line)
            index += 1
            continue
        start = index + 1
        while start < len(lines) and not lines[start].strip():
            start += 1
        end = start
        while end < len(lines) and row.fullmatch(lines[end]):
            end += 1
        if end - start < 2:
            raise RoleMarkerError(
                index + 1, "@@@TABLE の直後に表の見出し行と区切り行が必要です。"
            )
        if not divider.fullmatch(lines[start + 1]):
            raise RoleMarkerError(index + 1, "@@@TABLE の表に区切り行がありません。")
        key = f"WPCONVTABLEPLACEHOLDER{len(tables):06d}"
        while key in load_file:
            key += "X"
        tables[key] = ParsedBlock(
            "styled_table", [], lines=lines[start:end], styles=parsed[1]
        )
        output.extend(["", key, ""])
        index = end
    return "\n".join(output), tables


def _separate_table_from_plain_text(load_file: str) -> str:
    """両端に | のある表の後続本文を、空行なしでも別ブロックにします。"""
    lines = load_file.splitlines()
    result: list[str] = []
    fence: str | None = None
    in_layout = False
    fence_pattern = _rule("converters.markdown_role_markers", "FENCE_PATTERN")
    row = _rule("converters.markdown_it_converter", "TABLE_BOUNDARY_ROW")
    divider = _rule("converters.markdown_it_converter", "TABLE_BOUNDARY_DIVIDER")
    index = 0
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        fence_match = fence_pattern.match(line)
        if fence is not None:
            result.append(line)
            if (
                fence_match
                and fence_match.group(1)[0] == fence[0]
                and len(fence_match.group(1)) >= len(fence)
                and not stripped[len(fence_match.group(1)) :].strip()
            ):
                fence = None
            index += 1
            continue
        if fence_match:
            fence = fence_match.group(1)
        if stripped.startswith(":::"):
            in_layout = not in_layout
        if (
            not fence
            and not in_layout
            and index + 1 < len(lines)
            and row.fullmatch(line)
            and divider.fullmatch(lines[index + 1])
        ):
            while index < len(lines) and row.fullmatch(lines[index]):
                result.append(lines[index])
                index += 1
            if index < len(lines) and lines[index].strip():
                result.append("")
            continue
        result.append(line)
        index += 1
    return "\n".join(result)


def _protect_layouts(load_file: str) -> tuple[str, dict[str, ParsedBlock]]:
    """独自レイアウトを通常のMarkdown解析から切り離します。"""
    lines = load_file.splitlines()
    output: list[str] = []
    layouts: dict[str, ParsedBlock] = {}
    layout_name = ""
    layout_lines: list[str] = []
    fence: str | None = None
    in_pre = False

    def close_layout() -> None:
        nonlocal layout_name, layout_lines, in_pre
        key = f"WPCONVLAYOUTPLACEHOLDER{len(layouts):06d}"
        while key in load_file:
            key += "X"
        layouts[key] = ParsedBlock(
            "layout", [], lines=layout_lines[:], layout_name=layout_name
        )
        output.extend(["", key, ""])
        layout_name = ""
        layout_lines = []
        in_pre = False

    for line in lines:
        stripped = line.strip()
        fence_match = re.match(
            _rule("converters.markdown_it_converter", "protect_layouts_pattern_1"), line
        )
        if layout_name:
            if stripped == ":::" and not in_pre:
                close_layout()
                continue
            layout_lines.append(line)
            if layout_name.lower() == "html":
                if re.search(
                    _rule(
                        "converters.markdown_it_converter", "protect_layouts_pattern_2"
                    ),
                    line,
                    re.IGNORECASE,
                ):
                    in_pre = True
                if re.search(
                    _rule(
                        "converters.markdown_it_converter", "protect_layouts_pattern_3"
                    ),
                    line,
                    re.IGNORECASE,
                ):
                    in_pre = False
            continue
        if fence:
            output.append(line)
            if (
                fence_match
                and fence_match.group(1)[0] == fence[0]
                and len(fence_match.group(1)) >= len(fence)
                and not stripped[len(fence_match.group(1)) :].strip()
            ):
                fence = None
            continue
        if fence_match:
            fence = fence_match.group(1)
            output.append(line)
            continue
        if stripped.startswith(":::") and stripped != ":::":
            layout_name = stripped[3:].strip()
            if layout_name:
                continue
        # Markdownでは空行がないと独自の単独行記法が本文に結合される。
        if stripped == "[wpconv-toc]" or render_special_paragraph(stripped) is not None:
            output.extend(["", stripped, ""])
            continue
        output.append(line)
    if layout_name:
        close_layout()
    return "\n".join(output), layouts


def _collect_blocks(
    tokens: list[Token], layouts: dict[str, ParsedBlock]
) -> list[ParsedBlock]:
    """最上位の開始・終了トークンを一つのブロックへまとめます。"""
    blocks: list[ParsedBlock] = []
    index = 0
    while index < len(tokens):
        first = tokens[index]
        end = index + 1
        if first.nesting == 1:
            depth = 1
            while end < len(tokens) and depth:
                depth += tokens[end].nesting
                end += 1
        group = tokens[index:end]
        inline = next((token for token in group if token.type == "inline"), None)
        text = inline.content.strip() if inline else first.content.strip()
        if first.type == "paragraph_open" and text in layouts:
            blocks.append(layouts[text])
        elif first.type == "paragraph_open" and text == "[wpconv-toc]":
            blocks.append(ParsedBlock("toc", group))
        else:
            blocks.append(ParsedBlock(first.type, group, text=text))
        index = end
    return blocks


def _prepare_toc(blocks: list[ParsedBlock]) -> list[ParsedBlock]:
    """目次より後の見出しに重複しないアンカーを付けます。"""
    toc_indexes = [index for index, block in enumerate(blocks) if block.kind == "toc"]
    if not toc_indexes:
        return blocks
    used = {
        match.group(1)
        for block in blocks
        for match in re.finditer(
            _rule("converters.markdown_it_converter", "prepare_toc_pattern_1"),
            block.text,
        )
        if is_valid_anchor(match.group(1))
    }
    prepared = blocks[:]
    items: list[str] = []
    number = 1
    for index in range(toc_indexes[0] + 1, len(prepared)):
        block = prepared[index]
        if block.kind != "heading_open":
            continue
        title, explicit = split_anchor_suffix(block.text)
        if explicit:
            anchor = explicit
        else:
            while f"section-{number}" in used:
                number += 1
            anchor = f"section-{number}"
            used.add(anchor)
            number += 1
        prepared[index] = replace(block, anchor=anchor)
        items.append(
            _template("markdown_source", "toc_link", title=title, anchor=anchor)
        )
    for index in toc_indexes:
        prepared[index] = replace(prepared[index], lines=items)
    return prepared


def _render_inline(md: MarkdownIt, token: Token, env: dict[str, Any]) -> str:
    # この変換器はEditableMarkdownRendererで生成する。共通ProtocolにないAPIを明示する。
    renderer = cast(EditableMarkdownRenderer, md.renderer)
    html = renderer.renderInline(token.children or [], md.options, env).rstrip("\n")
    return _restore_unicode_fragment_links(html)


def _fence_language(info: str) -> str:
    return info.strip().split(maxsplit=1)[0] if info.strip() else ""


def _render_nested_fence(
    _renderer: Any, tokens: Sequence[Token], index: int, _options: Any, _env: Any
) -> str:
    """リストや引用内のコードフェンスにも同じ灰色枠を付けます。"""
    token = tokens[index]
    return create_framed_code_html(token.content, _fence_language(token.info)) + "\n"


def _restore_unicode_fragment_links(html: str) -> str:
    """WordPressのUnicodeアンカーIDに合わせてページ内リンクを戻します。"""

    def restore(match: re.Match[str]) -> str:
        anchor = unquote(match.group(1))
        if not is_valid_anchor(anchor):
            return match.group(0)
        return _template(
            "converters.markdown_it_converter",
            "restore",
            value_1=escape(anchor, quote=True),
        )

    return re.sub(
        _rule(
            "converters.markdown_it_converter",
            "restore_unicode_fragment_links_pattern_1",
        ),
        restore,
        html,
    )


def _render_block(block: ParsedBlock, md: MarkdownIt, env: dict[str, Any]) -> str:
    """トークンの種類に応じてGutenbergブロックを生成します。"""
    if block.kind == "layout":
        lines = block.lines or []
        if block.layout_name.lower() == "html":
            return create_html_block("\n".join(lines))
        return convert_markdown_layout_to_gutenberg(block.layout_name, lines)
    if block.kind == "toc":
        return create_list_block(block.lines or [], convert_inline_code=True)
    if block.kind == "styled_table":
        table_source = "\n".join(block.lines or [])
        table_blocks = _collect_blocks(md.parse(table_source, env), {})
        if len(table_blocks) != 1 or table_blocks[0].kind != "table_open":
            raise ValueError("@@@TABLE の直後に正しいMarkdown表が必要です。")
        return _render_table(table_blocks[0], md, env, block.styles)
    if block.kind == "paragraph_open":
        return _render_paragraph(block, md, env)
    if block.kind == "heading_open":
        return _render_heading(block, md, env)
    if block.kind == "fence":
        token = block.tokens[0]
        return create_framed_code_block(
            token.content.removesuffix("\n"), _fence_language(token.info)
        )
    if block.kind == "code_block":
        return create_code_block(block.tokens[0].content.removesuffix("\n"))
    if block.kind in {"bullet_list_open", "ordered_list_open"}:
        return _render_list(block, md, env)
    if block.kind == "blockquote_open":
        html = md.renderer.render(block.tokens, md.options, env).strip()
        html = html.replace(
            _template("converters.markdown_it_converter", "render_block_2"),
            _template("converters.markdown_it_converter", "render_block_3"),
            1,
        )
        return _template("converters.markdown_it_converter", "render_block", html=html)
    if block.kind == "table_open":
        return _render_table(block, md, env)
    if block.kind == "hr":
        from blocks.separator import create_separator_block

        return create_separator_block()
    return ""


def _render_paragraph(block: ParsedBlock, md: MarkdownIt, env: dict[str, Any]) -> str:
    raw = block.text
    special = render_special_paragraph(raw)
    if special is not None:
        return special
    if has_inline_anchor(raw):
        paragraph_text, anchor = split_anchor_suffix(raw)
        safe_html = format_inline_text(
            paragraph_text,
            line_break_html=_template(
                "converters.markdown_it_converter", "render_paragraph_5"
            ),
            convert_inline_code=True,
            convert_inline_anchor=True,
            convert_inline_image=True,
        )
        anchor_html = (
            _template(
                "converters.markdown_it_converter",
                "render_paragraph_6",
                value_1=escape(anchor, quote=True),
            )
            if anchor
            else ""
        )
        return create_html_block(
            _template(
                "converters.markdown_it_converter",
                "render_paragraph_3",
                anchor_html=anchor_html,
                safe_html=safe_html,
            )
        )
    if "\\\\" in raw:
        return render_legacy_line_break(raw)

    inline = next(token for token in block.tokens if token.type == "inline")
    if has_inline_image(raw):
        safe_html = _render_inline(md, inline, env).replace(" />", "/>")
        safe_html = _normalize_paragraph_breaks(safe_html)
        return create_html_block(
            _template(
                "converters.markdown_it_converter",
                "render_paragraph_4",
                safe_html=safe_html,
            )
        )
    content, anchor = split_anchor_suffix(raw)
    safe_html = _restore_unicode_fragment_links(
        md.renderInline(content, env).strip()
        if anchor
        else _render_inline(md, inline, env)
    )
    safe_html = _normalize_paragraph_breaks(safe_html)
    if anchor:
        attrs = json.dumps(
            {"anchor": anchor}, ensure_ascii=False, separators=(",", ":")
        )
        return _template(
            "converters.markdown_it_converter",
            "render_paragraph_2",
            attrs=attrs,
            value_2=escape(anchor, quote=True),
            safe_html=safe_html,
        )
    return _template(
        "converters.markdown_it_converter", "render_paragraph", safe_html=safe_html
    )


def _normalize_paragraph_breaks(html: str) -> str:
    """段落中の改行を従来のWordPress表示に合わせます。"""
    return format_generated_breaks(
        html.replace(
            _template(
                "converters.markdown_it_converter", "normalize_paragraph_breaks_3"
            ),
            _template(
                "converters.markdown_it_converter", "normalize_paragraph_breaks_4"
            ),
        ).replace(
            _template("converters.markdown_it_converter", "normalize_paragraph_breaks"),
            _template(
                "converters.markdown_it_converter", "normalize_paragraph_breaks_2"
            ),
        )
    )


def _render_heading(block: ParsedBlock, md: MarkdownIt, env: dict[str, Any]) -> str:
    level = int(block.tokens[0].tag[1])
    title, explicit = split_anchor_suffix(block.text)
    anchor = block.anchor or explicit
    inline = next(token for token in block.tokens if token.type == "inline")
    safe_html = (
        md.renderInline(title, env).strip()
        if explicit
        else _render_inline(md, inline, env)
    )
    attrs: dict[str, int | str] = {"level": level}
    anchor_html = ""
    if anchor:
        attrs["anchor"] = anchor
        anchor_html = _template(
            "converters.markdown_it_converter",
            "render_heading_anchor_html",
            value_1=escape(anchor, quote=True),
        )
    attributes = json.dumps(attrs, ensure_ascii=False, separators=(",", ":"))
    return _template(
        "converters.markdown_it_converter",
        "render_heading",
        attributes=attributes,
        level=level,
        anchor_html=anchor_html,
        safe_html=safe_html,
    )


def _render_list(block: ParsedBlock, md: MarkdownIt, env: dict[str, Any]) -> str:
    html = md.renderer.render(block.tokens, md.options, env).strip()
    parts = re.split(
        _rule("converters.markdown_it_converter", "render_list_pattern_1"),
        html,
        flags=re.IGNORECASE | re.DOTALL,
    )
    html = "".join(
        part
        if index % 2
        else re.sub(
            _rule("converters.markdown_it_converter", "render_list_pattern_2"), "", part
        )
        for index, part in enumerate(parts)
    )
    html = html.replace(
        _template("converters.markdown_it_converter", "render_list_2"), ""
    ).replace(_template("converters.markdown_it_converter", "render_list"), "")
    tag = "ol" if block.kind == "ordered_list_open" else "ul"
    if (
        html.count(_template("converters.markdown_it_converter", "render_list_3"))
        + html.count(_template("converters.markdown_it_converter", "render_list_4"))
        == 1
    ):
        html = html.replace(
            _template("converters.markdown_it_converter", "render_list_5", tag=tag),
            _template("converters.markdown_it_converter", "render_list_6", tag=tag),
            1,
        )
    return create_html_block(html)


def _render_table(
    block: ParsedBlock,
    md: MarkdownIt,
    env: dict[str, Any],
    styles: dict[str, str] | None = None,
) -> str:
    headers: list[str] = []
    rows: list[list[str]] = []
    alignments: list[str | None] = []
    row: list[str] = []
    in_head = False
    in_body = False
    cell_tag = ""
    for token in block.tokens:
        if token.type == "thead_open":
            in_head = True
        elif token.type == "thead_close":
            in_head = False
        elif token.type == "tbody_open":
            in_body = True
        elif token.type == "tbody_close":
            in_body = False
        elif token.type == "tr_open":
            row = []
        elif token.type in {"th_open", "td_open"}:
            cell_tag = token.tag
            if in_head:
                style = str(token.attrGet("style") or "")
                alignments.append(style.removeprefix("text-align:") if style else None)
        elif token.type == "inline" and cell_tag:
            row.append(_render_inline(md, token, env))
        elif token.type in {"th_close", "td_close"}:
            cell_tag = ""
        elif token.type == "tr_close":
            if in_head:
                headers = row
            elif in_body:
                rows.append(row)
    table_converter = markdown_rules.MARKDOWN_TABLE_RULE["converter"]
    return table_converter(
        headers, rows, alignments=alignments, preserve_html=True, style_overrides=styles
    )


def _normalize_output(rendered: list[str]) -> str:
    """既存の段落・リスト統合規則を維持します。"""
    plain_start = _template(
        "converters.markdown_it_converter", "normalize_output_plain_start"
    )
    plain_end = _template(
        "converters.markdown_it_converter", "normalize_output_plain_end"
    )
    blocks: list[str] = []
    for block in rendered:
        if not block:
            continue
        if (
            blocks
            and blocks[-1].startswith(plain_start)
            and blocks[-1].endswith(plain_end)
            and block.startswith(plain_start)
            and block.endswith(plain_end)
        ):
            previous = blocks.pop()
            blocks.append(
                previous.removesuffix(plain_end)
                + _template("converters.markdown_it_converter", "normalize_output")
                + block.removeprefix(plain_start)
            )
        else:
            blocks.append(block)
    return normalize_adjacent_list_blocks("\n\n".join(blocks))
