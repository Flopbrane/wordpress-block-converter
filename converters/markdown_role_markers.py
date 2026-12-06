"""単独行の @@@ マーカーを WordPress 変換前の Markdown/HTML に展開します。"""
from __future__ import annotations

import re
from dataclasses import dataclass

from blocks.code import escape_code_text
from blocks.inline import format_inline_text

SPACER_HEIGHT = 25
ROLE_STYLES: dict[str, tuple[str, str, str]] = {
    "IMPORTANT": ("#705000", "#FFF3B0", "20px"),
    "INFO": ("#24445C", "#E8F4FC", ""),
    "ADVICE": ("#165C59", "#DEF5F2", ""),
    "CAUTION": ("#8A4B08", "#FFF0DB", ""),
    "WARNING": ("#A51D32", "#FDE8EC", "20px"),
    "BOX": ("#244B35", "#EDF9ED", ""),
}
FENCE_PATTERN = re.compile(r"^ {0,3}(`{3,}|~{3,})")
LANGUAGE_PATTERN = re.compile(r"[A-Za-z][A-Za-z0-9_+.#-]*\Z")
MARKER_PATTERN = re.compile(r"^@@@[A-Za-z]+$")
LEADING_INDENT_PATTERN = re.compile(r"^(?:[ \t]|&#x20;|&#32;)*", re.IGNORECASE)
SPACE_ENTITY_PATTERN = re.compile(r"&#(?:x20|32);", re.IGNORECASE)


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
    role_start = 0
    role_fence: str | None = None
    role_fence_start = 0
    fence: str | None = None
    in_layout = False

    for line_number, line in enumerate(load_file.splitlines(), start=1):
        marker = line.strip()
        fence_match = FENCE_PATTERN.match(line)
        if role_name is not None:
            if role_fence is not None:
                role_lines.append(line)
                if _is_fence_close(line, fence_match, role_fence):
                    role_fence = None
                continue
            if fence_match:
                language = line[fence_match.end():].strip()
                if language and not LANGUAGE_PATTERN.fullmatch(language):
                    raise RoleMarkerError(
                        line_number,
                        f"@@@{role_name} 内のコードフェンスの言語指定が不正です: {language}",
                        "言語名は英字で始め、英数字・_・+・.・#・- だけを使ってください。",
                    )
                role_fence = fence_match.group(1)
                role_fence_start = line_number
                role_lines.append(line)
                continue
            if marker == "@@@END":
                if not any(part.strip() for part in role_lines):
                    raise RoleMarkerError(role_start, f"@@@{role_name} の本文が空です。")
                output.extend(_render_role(role_name, role_lines))
                role_name = None
                role_lines = []
            elif marker in {"@@@", "@@@TOC"} or MARKER_PATTERN.fullmatch(marker):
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
        if marker.startswith(":::"):
            in_layout = not in_layout
            output.append(line)
            continue
        if in_layout:
            output.append(line)
            continue

        if marker.startswith("@@@") and marker.removeprefix("@@@") in ROLE_STYLES:
            role_name = marker.removeprefix("@@@")
            role_start = line_number
        elif marker == "@@@":
            output.append(f"[spacer:{SPACER_HEIGHT}]")
        elif marker == "@@@TOC":
            output.append("[wpconv-toc]")
        elif marker == "@@@END":
            raise RoleMarkerError(line_number, "対応する開始マーカーがない @@@END です。")
        elif MARKER_PATTERN.fullmatch(marker):
            raise RoleMarkerError(line_number, f"未対応のマーカーです: {marker}")
        else:
            output.append(line)

    if role_fence is not None:
        raise RoleMarkerError(
            role_fence_start,
            f"@@@{role_name} 内のコードフェンスが閉じられていません。",
            f"{role_fence} でコードを閉じてから @@@END を置いてください。",
        )
    if role_name is not None:
        raise RoleMarkerError(role_start, f"@@@{role_name} に対応する @@@END がありません。")
    return "\n".join(output)


def _render_role(role_name: str, role_lines: list[str]) -> list[str]:
    color, background, font_size = ROLE_STYLES[role_name]
    style = (
        f"display:inline-block;color:{color};background-color:{background};border:1px solid {color};"
        f"border-left:4px solid {color};border-radius:10px;padding:14px 16px;"
        "margin:1.5em 0;font-weight:bold;line-height:1.8;"
    )
    if font_size:
        style += f"font-size:{font_size};"
    paragraphs: list[str] = []
    current: list[str] = []
    indented_lines: list[str] = []
    indent_width = 0
    pending_blank_lines = 0
    code_lines: list[str] = []
    code_fence: str | None = None
    language = ""

    def flush_paragraph() -> None:
        if current:
            safe_text = format_inline_text("\n".join(current), line_break_html="<br>", convert_inline_code=True)
            paragraphs.append(f"<p>{safe_text}</p>")
            current.clear()

    def flush_indented() -> None:
        nonlocal indent_width, pending_blank_lines
        if indented_lines:
            safe_text = format_inline_text(
                "\n".join(indented_lines), line_break_html="<br>", convert_inline_code=True
            )
            if paragraphs and paragraphs[-1].startswith('<span style="display:inline-block;'):
                paragraphs.append("<br>")
            paragraphs.append(
                f'<span style="display:inline-block;padding-left:{indent_width}ch;'
                f'white-space:pre-wrap;">{safe_text}</span>'
            )
            indented_lines.clear()
        indent_width = 0
        pending_blank_lines = 0

    for line in role_lines:
        fence_match = FENCE_PATTERN.match(line)
        if code_fence is not None:
            if _is_fence_close(line, fence_match, code_fence):
                language_class = f' class="language-{language}"' if language else ""
                safe_code = escape_code_text("\n".join(code_lines))
                paragraphs.append(
                    '<pre style="overflow-x:auto;white-space:pre;font-family:monospace;'
                    'font-weight:normal;"><code'
                    f'{language_class}>{safe_code}</code></pre>'
                )
                code_lines.clear()
                code_fence = None
            else:
                code_lines.append(line)
            continue
        if fence_match:
            flush_paragraph()
            flush_indented()
            code_fence = fence_match.group(1)
            language = line[fence_match.end():].strip()
            continue
        if not line.strip():
            if indented_lines:
                pending_blank_lines += 1
            else:
                flush_paragraph()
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
    return [":::html", f'<div style="{style}">', *paragraphs, "</div>", ":::"]


def _split_leading_indent(line: str) -> tuple[int, str]:
    """行頭の半角スペース・タブ・スペース参照を表示用の列数にします。"""
    match = LEADING_INDENT_PATTERN.match(line)
    prefix = match.group(0) if match else ""
    expanded_prefix = SPACE_ENTITY_PATTERN.sub(" ", prefix).expandtabs(4)
    return len(expanded_prefix), line[len(prefix):]


def _is_fence_close(line: str, fence_match: re.Match[str] | None, fence: str) -> bool:
    return bool(
        fence_match
        and fence_match.group(1)[0] == fence[0]
        and len(fence_match.group(1)) >= len(fence)
        and not line[fence_match.end():].strip()
    )
