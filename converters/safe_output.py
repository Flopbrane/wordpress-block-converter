"""辞書による書式調整後にも適用する、安全モードの最終検査。"""

from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from urllib.parse import urlsplit

# 表示用辞書からは拡張できない、安全モードの最大許可範囲です。
SAFE_TAGS = frozenset(
    [
        "p",
        "h2",
        "h3",
        "h4",
        "h5",
        "strong",
        "em",
        "br",
        "hr",
        "ul",
        "ol",
        "li",
        "a",
        "img",
        "figure",
        "table",
        "thead",
        "tbody",
        "tfoot",
        "tr",
        "th",
        "td",
        "pre",
        "code",
    ]
)
SAFE_ATTRIBUTES = frozenset(
    [
        "id",
        "class",
        "title",
        "alt",
        "href",
        "src",
        "target",
        "rel",
        "scope",
        "colspan",
        "rowspan",
        "data-align",
    ]
)
SAFE_BLOCKS = frozenset(
    ["paragraph", "heading", "list", "list-item", "table", "code", "separator", "html"]
)


def requires_safe_output(mode: str) -> bool:
    return mode in {"middle", "office", "high-security", "hi-security"}


def _unique_attributes(pairs):
    attributes = {}
    for name, value in pairs:
        if name in attributes:
            raise ValueError("最終出力のブロック属性が重複しています。")
        attributes[name] = value
    return attributes


def is_safe_url(url: str, *, image: bool = False) -> bool:
    if (
        not url
        or any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in url)
        or "\\" in url
    ):
        return False
    if url.startswith("/"):
        return not url.startswith("//")
    if url.startswith("#"):
        return not image
    try:
        parsed = urlsplit(url)
        if parsed.scheme.lower() == "https":
            return (
                bool(parsed.hostname)
                and parsed.username is None
                and parsed.password is None
                and (parsed.port is None or 0 < parsed.port <= 65535)
            )
        return (
            not image
            and parsed.scheme.lower() in {"mailto", "tel"}
            and bool(parsed.path)
            and not parsed.netloc
        )
    except ValueError:
        return False


class _SafeOutputValidator(HTMLParser):
    def handle_starttag(self, tag, attrs):
        if tag not in SAFE_TAGS:
            raise ValueError("安全モードの最終出力に未許可のタグがあります。")
        names: set[str] = set()
        for name, value in attrs:
            if name not in SAFE_ATTRIBUTES or name in names:
                raise ValueError("安全モードの最終出力に未許可・重複属性があります。")
            names.add(name)
            if name in {"href", "src"} and not is_safe_url(
                value or "", image=name == "src"
            ):
                raise ValueError("安全モードの最終出力に未許可のURLがあります。")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag not in SAFE_TAGS:
            raise ValueError("安全モードの最終出力に未許可の終了タグがあります。")

    def handle_decl(self, decl):
        raise ValueError("安全モードでは文書型宣言を出力できません。")

    def handle_comment(self, data):
        match = re.fullmatch(r"\s*(/)?wp:([a-z-]+)(?:\s+(\{.*\}))?\s*", data, re.DOTALL)
        if not match or match[2] not in SAFE_BLOCKS:
            raise ValueError("安全モードの最終出力に未許可のコメントがあります。")
        if match[3]:
            try:
                attrs = json.loads(match[3], object_pairs_hook=_unique_attributes)
            except (ValueError, RecursionError) as error:
                raise ValueError("最終出力のブロック属性が不正です。") from error
            if not isinstance(attrs, dict) or set(attrs) - {
                "level",
                "anchor",
                "ordered",
            }:
                raise ValueError("最終出力のブロック属性は許可されていません。")
            for name, value in attrs.items():
                valid = (
                    name == "level"
                    and match[2] == "heading"
                    and type(value) is int
                    and 2 <= value <= 5
                    or name == "ordered"
                    and match[2] == "list"
                    and type(value) is bool
                    or name == "anchor"
                    and match[2] in {"paragraph", "heading"}
                    and isinstance(value, str)
                    and len(value) <= 256
                    and bool(re.fullmatch(r"[^\s#<>\"'=&]+", value))
                )
                if not valid:
                    raise ValueError("最終出力のブロック属性値が不正です。")


def validate_safe_output(save_file: str) -> str:
    """内容を再直列化せずに検査し、安全でない出力の保存を止めます。"""
    parser = _SafeOutputValidator(convert_charrefs=False)
    parser.feed(save_file)
    parser.close()
    return save_file
