"""単独行の @@@ マーカーを WordPress 変換前の Markdown/HTML に展開します。"""
from __future__ import annotations

import re
from dataclasses import dataclass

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
MARKER_PATTERN = re.compile(r"^@@@[A-Za-z]+$")


@dataclass(frozen=True)
class RoleMarkerError(ValueError):
    """@@@ マーカーの行番号を持つ変換エラー。"""

    line_number: int
    detail: str

    def __str__(self) -> str:
        return f"{self.line_number}行目: {self.detail}"


def expand_role_markers(load_file: str) -> str:
    """コードと既存レイアウトを避け、完全一致のマーカーだけ展開します。"""
    output: list[str] = []
    role_lines: list[str] = []
    role_name: str | None = None
    role_start = 0
    fence: str | None = None
    in_layout = False

    for line_number, line in enumerate(load_file.splitlines(), start=1):
        marker = line.strip()
        fence_match = FENCE_PATTERN.match(line)
        if role_name is not None:
            if fence_match:
                raise RoleMarkerError(line_number, f"@@@{role_name} の中にコードフェンスは置けません。")
            if marker == "@@@END":
                if not any(part.strip() for part in role_lines):
                    raise RoleMarkerError(role_start, f"@@@{role_name} の本文が空です。")
                output.extend(_render_role(role_name, role_lines))
                role_name = None
                role_lines = []
            elif marker in {"@@@", "@@@TOC"} or MARKER_PATTERN.fullmatch(marker):
                raise RoleMarkerError(line_number, f"@@@{role_name} の範囲内に別のマーカーがあります。先に @@@END を置いてください。")
            else:
                role_lines.append(line)
            continue

        if fence is not None:
            output.append(line)
            if fence_match and fence_match.group(1)[0] == fence[0] and len(fence_match.group(1)) >= len(fence) and not line[fence_match.end():].strip():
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

    if role_name is not None:
        raise RoleMarkerError(role_start, f"@@@{role_name} に対応する @@@END がありません。")
    return "\n".join(output)


def _render_role(role_name: str, role_lines: list[str]) -> list[str]:
    color, background, font_size = ROLE_STYLES[role_name]
    style = (
        f"color:{color};background-color:{background};border:1px solid {color};"
        f"border-left:4px solid {color};border-radius:10px;padding:14px 16px;"
        "margin:1.5em 0;font-weight:bold;line-height:1.8;"
    )
    if font_size:
        style += f"font-size:{font_size};"
    paragraphs: list[str] = []
    current: list[str] = []
    for line in [*role_lines, ""]:
        if line.strip():
            current.append(line.strip())
        elif current:
            safe_text = format_inline_text("\n".join(current), line_break_html="<br>", convert_inline_code=True)
            paragraphs.append(f"<p>{safe_text}</p>")
            current = []
    return [":::html", f'<div style="{style}">', *paragraphs, "</div>", ":::"]
