"""@@@ マーカーの種類別変換と構文チェック。"""
from __future__ import annotations

from pathlib import Path

import pytest

from converters.markdown_converter import convert_markdown_to_gutenberg
from converters.markdown_role_markers import (
    ROLE_STYLES,
    RoleMarkerError,
    expand_role_markers,
)
from lint import lint_wp_html
from main import convert_file
from text_editor.markdown_linter import lint_markdown


@pytest.mark.parametrize("role", list(ROLE_STYLES))
def test_each_role_uses_its_own_colors_and_html_block(role: str) -> None:
    color, background, font_size = ROLE_STYLES[role]
    save_file = convert_markdown_to_gutenberg(
        f"前の文章\n\n@@@{role}\n注意 **重要** と [資料](https://example.com)\n@@@END\n\n後の文章"
    )

    assert save_file.count("<!-- wp:html -->") == 1
    assert f"color:{color};background-color:{background};" in save_file
    assert f"font-size:{font_size};" in save_file if font_size else "font-size:" not in save_file
    assert '<strong>重要</strong>' in save_file
    assert 'href="https://example.com"' in save_file
    assert "@@@" not in save_file
    assert "<!-- wp:paragraph -->" in save_file
    assert not [issue for issue in lint_wp_html(save_file) if issue.level == "error"]


def test_spacer_and_toc_use_existing_blocks() -> None:
    save_file = convert_markdown_to_gutenberg(
        "# 記事\n\n@@@TOC\n\n@@@\n\n## 章 {#section}\n\n本文"
    )
    assert '[wpconv-toc]' not in save_file
    assert 'href="#section"' in save_file
    assert '<!-- wp:spacer {"height":"25px"} -->' in save_file
    assert "@@@" not in save_file


def test_markers_inside_code_and_html_layout_remain_literal() -> None:
    load_file = "```text\n@@@WARNING\n@@@END\n```\n\n:::html\n<div>@@@</div>\n:::"
    save_file = convert_markdown_to_gutenberg(load_file)
    assert "@@@WARNING" in save_file
    assert "<div>@@@</div>" in save_file
    assert "wp:spacer" not in save_file


def test_inline_at_signs_are_not_markers() -> None:
    save_file = convert_markdown_to_gutenberg("本文 @@@WARNING 文字")
    assert "@@@WARNING" in save_file
    assert "wp:html" not in save_file


@pytest.mark.parametrize(
    ("load_file", "line_number"),
    [
        ("@@@END", 1),
        ("@@@UNKNOWN", 1),
        ("@@@INFO\n本文", 1),
        ("@@@INFO\n@@@END", 1),
        ("@@@INFO\n本文\n@@@WARNING", 3),
        ("@@@INFO\n```\ncode\n```\n@@@END", 2),
    ],
)
def test_invalid_marker_pair_reports_line(load_file: str, line_number: int) -> None:
    with pytest.raises(RoleMarkerError) as error:
        expand_role_markers(load_file)
    assert error.value.line_number == line_number
    assert any(issue.level == "error" and issue.line == line_number for issue in lint_markdown(load_file))


def test_role_body_is_escaped_and_paragraphs_are_separate() -> None:
    save_file = convert_markdown_to_gutenberg("@@@BOX\n<unsafe>\n\n次の段落\n@@@END")
    assert "<unsafe>" not in save_file
    assert "&lt;unsafe&gt;" in save_file
    assert "<p>次の段落</p>" in save_file
    assert "</p>\n<p>" in save_file


def test_markdown_file_conversion_expands_markers(tmp_path: Path) -> None:
    load_file_path = tmp_path / "article.md"
    save_file_path = tmp_path / "article.wp_html"
    load_file_path.write_text("@@@CAUTION\n公式情報を確認\n@@@END\n\n@@@", encoding="utf-8")

    convert_file(load_file_path, save_file_path)

    save_file = save_file_path.read_text(encoding="utf-8")
    assert "background-color:#FFF0DB" in save_file
    assert "<!-- wp:spacer" in save_file
    assert "@@@" not in save_file
