"""MarkdownのWordPress変換入口です。標準構文解析はmarkdown-it-pyへ委ねます。"""
from __future__ import annotations

from converters.markdown_it_converter import convert_with_markdown_it


def convert_markdown_to_gutenberg(load_file: str) -> str:
    """MarkdownをGutenberg互換HTMLへ変換します。"""
    return convert_with_markdown_it(load_file)
