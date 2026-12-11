"""Markdownで指定したページ内リンク先のIDを扱います。"""

from __future__ import annotations

from typing import Any

from dictionaries.rule_loader import get_rule as _rule


def is_valid_anchor(anchor: str) -> bool:
    """WordPressのアンカー欄で扱いやすい、空白のないIDか調べます。"""
    return bool(
        anchor
        and anchor[0].isalpha()
        and all(character.isalnum() or character in "-_.:" for character in anchor[1:])
    )


def split_anchor_suffix(text: str) -> tuple[str, str | None]:
    """行末の ``{#id}`` を本文とリンク先IDに分けます。"""
    match = _rule("blocks.anchor", "ANCHOR_SUFFIX_PATTERN").fullmatch(text.strip())
    if (
        match is None
        or not match.group(1).strip()
        or not is_valid_anchor(match.group(2))
    ):
        return text, None
    return match.group(1).rstrip(), match.group(2)


def __getattr__(name: str) -> Any:
    """JSONの変換辞書を読み込みます。"""
    return _rule("blocks.anchor", name)
