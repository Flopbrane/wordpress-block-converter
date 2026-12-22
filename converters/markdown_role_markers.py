"""単独行の @@@ マーカーを WordPress 変換前の Markdown/HTML に展開します。"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from blocks.code import create_framed_code_html
from blocks.inline import format_inline_text
from blocks.readable_html import format_generated_css
from dictionaries.rule_loader import get_rule as _rule
from dictionaries.rule_loader import render_template as _template
from marker_style_spec import MarkerStyleError, parse_marker


@dataclass(frozen=True)
class RoleMarkerError(ValueError):
    """@@@ マーカーの行番号を持つ変換エラー。"""

    line_number: int
    detail: str
    suggestion: str = ""

    def __str__(self) -> str:
        return f"{self.line_number}行目: {self.detail}"


def expand_role_markers(load_file: str) -> str:
    """コードと既存レイアウトを避け、完全一致のマーカーだけ展開します。"""
    output: list[str] = []
    role_lines: list[str] = []
    role_name: str | None = None
    role_styles: dict[str, str] = {}
    role_start = 0
    role_fence: str | None = None
    role_fence_start = 0
    fence: str | None = None
    in_layout = False

    for line_number, line in enumerate(load_file.splitlines(), start=1):
        marker = line.strip()
        fence_match = _rule("converters.markdown_role_markers", "FENCE_PATTERN").match(
            line
        )
        if role_name is not None:
            if role_fence is not None:
                role_lines.append(line)
                if _is_fence_close(line, fence_match, role_fence):
                    role_fence = None
                continue
            if fence_match:
                language = line[fence_match.end() :].strip()
                if language and not _rule(
                    "converters.markdown_role_markers", "LANGUAGE_PATTERN"
                ).fullmatch(language):
                    raise RoleMarkerError(
                        line_number,
                        f"{_rule('converters.markdown_role_markers', 'MARKER_PREFIX')}{role_name} 内のコードフェンスの言語指定が不正です: {language}",
                        "言語名は英字で始め、英数字・_・+・.・#・- だけを使ってください。",
                    )
                role_fence = fence_match.group(1)
                role_fence_start = line_number
                role_lines.append(line)
                continue
            if marker.startswith("@@@END"):
                try:
                    end_marker = parse_marker(marker)
                except MarkerStyleError as error:
                    raise RoleMarkerError(line_number, str(error)) from error
            else:
                end_marker = None
            if end_marker is not None and end_marker[0] == "END":
                if not any(part.strip() for part in role_lines):
                    raise RoleMarkerError(
                        role_start,
                        f"{_rule('converters.markdown_role_markers', 'MARKER_PREFIX')}{role_name} の本文が空です。",
                    )
                output.extend(_render_role(role_name, role_lines, role_styles))
                role_name = None
                role_styles = {}
                role_lines = []
            elif marker.startswith("@@@"):
                # TABLE は囲み枠ではないため、枠内に置くことはできません。
                raise RoleMarkerError(
                    line_number,
                    f"@@@{role_name} の範囲内に別のマーカーがあります。",
                    "入れ子にせず、先に @@@END で枠を閉じてください。",
                )
            else:
                role_lines.append(line)
            continue

        if fence is not None:
            output.append(line)
            if _is_fence_close(line, fence_match, fence):
                fence = None
            continue
        if fence_match:
            fence = fence_match.group(1)
            output.append(line)
            continue
        if marker.startswith(
            _rule("converters.markdown_role_markers", "LAYOUT_PREFIX")
        ):
            in_layout = not in_layout
            output.append(line)
            continue
        if in_layout:
            output.append(line)
            continue

        try:
            parsed = parse_marker(marker) if marker != "@@@" else None
        except MarkerStyleError as error:
            raise RoleMarkerError(line_number, str(error)) from error
        if parsed is not None and parsed[0] in _rule(
            "converters.markdown_role_markers", "ROLE_STYLES"
        ):
            role_name, role_styles = parsed
            role_start = line_number
        elif marker == _rule("converters.markdown_role_markers", "SPACER_MARKER"):
            output.append(
                _template(
                    "markdown_source",
                    "spacer",
                    height=_rule("converters.markdown_role_markers", "SPACER_HEIGHT"),
                )
            )
        elif parsed is not None and parsed[0] == "TABLE":
            output.append(line)
        elif parsed is not None and parsed[0] == "END":
            raise RoleMarkerError(
                line_number, "対応する開始マーカーがない @@@END です。"
            )
        elif _rule("converters.markdown_role_markers", "MARKER_PATTERN").fullmatch(
            marker
        ):
            raise RoleMarkerError(line_number, f"未対応のマーカーです: {marker}")
        else:
            output.append(line)

    if role_fence is not None:
        raise RoleMarkerError(
            role_fence_start,
            f"{_rule('converters.markdown_role_markers', 'MARKER_PREFIX')}{role_name} 内のコードフェンスが閉じられていません。",
            f"{role_fence} でコードを閉じてから @@@END を置いてください。",
        )
    if role_name is not None:
        raise RoleMarkerError(
            role_start,
            f"{_rule('converters.markdown_role_markers', 'MARKER_PREFIX')}{role_name} に対応する @@@END がありません。",
        )
    return "\n".join(output)


def _render_role(
    role_name: str, role_lines: list[str], overrides: dict[str, str] | None = None
) -> list[str]:
    color, background, font_size = _rule(
        "converters.markdown_role_markers", "ROLE_STYLES"
    )[role_name]
    style = _template(
        "converters.markdown_role_markers",
        "render_role_style",
        color=color,
        background=background,
    )
    if font_size:
        style += _template(
            "converters.markdown_role_markers", "render_role", font_size=font_size
        )
    if overrides:
        declarations = dict(item.split(":", 1) for item in style.split(";") if item)
        declarations.update(overrides)
        style = (
            ";".join(f"{name}:{value}" for name, value in declarations.items()) + ";"
        )
    paragraphs: list[str] = []
    current: list[str] = []
    indented_lines: list[str] = []
    indent_width = 0
    pending_blank_lines = 0
    code_lines: list[str] = []
    code_fence: str | None = None
    language = ""
    blank_lines = 0
    previous_is_text = False

    def append_text(safe_html: str) -> None:
        nonlocal blank_lines, previous_is_text
        # 枠内の本文は段落タグにせず、文字列と字下げspanを改行でつなぎます。
        if previous_is_text:
            paragraphs.append(
                _template("converters.markdown_role_markers", "append_text")
                * (blank_lines + 1)
            )
        paragraphs.append(safe_html)
        blank_lines = 0
        previous_is_text = True

    def flush_paragraph() -> None:
        if current:
            safe_text = format_inline_text(
                "\n".join(current),
                line_break_html=_template(
                    "converters.markdown_role_markers", "flush_paragraph"
                ),
                convert_inline_code=True,
            )
            append_text(safe_text)
            current.clear()

    def flush_indented() -> None:
        nonlocal indent_width, pending_blank_lines, blank_lines
        if indented_lines:
            safe_text = format_inline_text(
                "\n".join(indented_lines),
                line_break_html=_template(
                    "converters.markdown_role_markers", "flush_indented_2"
                ),
                convert_inline_code=True,
                readable_breaks=False,
            )
            append_text(
                _template(
                    "converters.markdown_role_markers",
                    "flush_indented",
                    indent_width=indent_width,
                    safe_text=safe_text,
                )
            )
            indented_lines.clear()
            blank_lines += pending_blank_lines
        indent_width = 0
        pending_blank_lines = 0

    for line in role_lines:
        fence_match = _rule("converters.markdown_role_markers", "FENCE_PATTERN").match(
            line
        )
        if code_fence is not None:
            if _is_fence_close(line, fence_match, code_fence):
                paragraphs.append(
                    create_framed_code_html("\n".join(code_lines), language)
                )
                previous_is_text = False
                blank_lines = 0
                code_lines.clear()
                code_fence = None
            else:
                code_lines.append(line)
            continue
        if fence_match:
            flush_paragraph()
            flush_indented()
            blank_lines = 0
            code_fence = fence_match.group(1)
            language = line[fence_match.end() :].strip()
            continue
        if not line.strip():
            if indented_lines:
                pending_blank_lines += 1
            else:
                flush_paragraph()
                blank_lines += 1
            continue
        line_indent, content = _split_leading_indent(line)
        if line_indent:
            flush_paragraph()
            if indented_lines and line_indent != indent_width:
                flush_indented()
            if not indented_lines:
                indent_width = line_indent
            indented_lines.extend([""] * pending_blank_lines)
            indented_lines.append(content)
            pending_blank_lines = 0
            continue
        flush_indented()
        current.append(line.strip())
    flush_paragraph()
    flush_indented()
    return [
        _rule("converters.markdown_role_markers", "HTML_LAYOUT_START"),
        _template(
            "converters.markdown_role_markers",
            "render_role_2",
            style=format_generated_css(style),
        ),
        *paragraphs,
        _template("converters.markdown_role_markers", "render_role_3"),
        _rule("converters.markdown_role_markers", "LAYOUT_PREFIX"),
    ]


def _split_leading_indent(line: str) -> tuple[int, str]:
    """行頭の半角スペース・タブ・スペース参照を表示用の列数にします。"""
    match = _rule("converters.markdown_role_markers", "LEADING_INDENT_PATTERN").match(
        line
    )
    prefix = match.group(0) if match else ""
    expanded_prefix = (
        _rule("converters.markdown_role_markers", "SPACE_ENTITY_PATTERN")
        .sub(" ", prefix)
        .expandtabs(_rule("converters.markdown_role_markers", "INDENT_TAB_SIZE"))
    )
    return len(expanded_prefix), line[len(prefix) :]


def _is_fence_close(line: str, fence_match: re.Match[str] | None, fence: str) -> bool:
    return bool(
        fence_match
        and fence_match.group(1)[0] == fence[0]
        and len(fence_match.group(1)) >= len(fence)
        and not line[fence_match.end() :].strip()
    )


def __getattr__(name: str) -> Any:
    """JSONの変換辞書を読み込みます。"""
    return _rule("converters.markdown_role_markers", name)
