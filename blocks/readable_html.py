"""生成中のHTML断片だけに適用する、内容を再直列化しない整形処理。"""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from dictionaries.rule_loader import REPLACE_BLOCKS, load_json, load_json_path


def formatting_options() -> dict[str, Any]:
    # 古い編集用辞書でも新しい設定は同梱辞書から補います。
    data = load_json(REPLACE_BLOCKS)
    if "html_readability" not in data:
        data = load_json_path(
            Path(__file__).resolve().parents[1] / "dictionaries" / REPLACE_BLOCKS
        )
    options = data["html_readability"]
    if (
        not isinstance(options, dict)
        or not isinstance(options.get("indent"), str)
        or options["indent"].strip(" \t")
        or type(options.get("css_line_length")) is not int
        or options["css_line_length"] < 1
    ):
        raise ValueError(
            "html_readability requires whitespace indent and positive css_line_length"
        )
    return options


class _BreakPositions(HTMLParser):
    def __init__(self, source: str) -> None:
        super().__init__(convert_charrefs=False)
        self.offsets = [0]
        self.offsets.extend(
            index + 1 for index, char in enumerate(source) if char == "\n"
        )
        self.stack: list[tuple[str, bool]] = []
        self.breaks: list[tuple[int, int]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        protected = (
            bool(self.stack and self.stack[-1][1])
            or tag
            in {
                "pre",
                "code",
                "script",
                "style",
                "textarea",
                "svg",
                "math",
            }
            or any(
                name == "style" and "white-space" in (value or "").lower()
                for name, value in attrs
            )
        )
        if tag == "br" and not protected:
            line, column = self.getpos()
            start = self.offsets[line - 1] + column
            self.breaks.append((start, start + len(self.get_starttag_text() or "")))
        if tag not in {
            "area",
            "base",
            "br",
            "col",
            "embed",
            "hr",
            "img",
            "input",
            "link",
            "meta",
            "param",
            "source",
            "track",
            "wbr",
        }:
            self.stack.append((tag, protected))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        depth = len(self.stack)
        self.handle_starttag(tag, attrs)
        del self.stack[depth:]

    def handle_endtag(self, tag: str) -> None:
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break


def format_generated_breaks(html: str) -> str:
    """BR連続列の末尾だけに改行を補い、既存の空白・タグ表記を保持します。"""
    if "<br" not in html.lower():
        return html
    parser = _BreakPositions(html)
    parser.feed(html)
    parser.close()
    parts: list[str] = []
    previous = 0
    for index, (_, end) in enumerate(parser.breaks):
        if index + 1 < len(parser.breaks) and parser.breaks[index + 1][0] == end:
            continue
        if html[end : end + 1] in {"\n", "\r"}:
            continue
        parts.extend((html[previous:end], "\n"))
        previous = end
    parts.append(html[previous:])
    return "".join(parts)


def format_generated_css(
    css: str, continuation: str = "", *, line_length: int | None = None
) -> str:
    """長い生成CSSを、文字列・コメント・関数の外側の宣言末尾で折ります。"""
    limit = formatting_options()["css_line_length"] if line_length is None else line_length
    if len(css) <= limit or "--" in css or "&" in css:
        return css
    quote = ""
    escaped = False
    comment = False
    depth = 0
    parts: list[str] = []
    previous = 0
    for index, char in enumerate(css):
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if comment:
            if css[index - 1 : index + 1] == "*/":
                comment = False
            continue
        if quote:
            if char == quote:
                quote = ""
            continue
        if char in "\"'":
            quote = char
        elif css[index : index + 2] == "/*":
            comment = True
        elif char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif (
            char == ";"
            and depth == 0
            and index + 1 < len(css)
            and not css[index + 1].isspace()
        ):
            parts.extend((css[previous : index + 1], "\n", continuation))
            previous = index + 1
    parts.append(css[previous:])
    return css if quote or comment or depth else "".join(parts)
