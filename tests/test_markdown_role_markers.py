"""@@@ マーカーの種類別変換と構文チェック。"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import converters.markdown_role_markers as markdown_role_markers_rules
from converters.markdown_converter import convert_markdown_to_gutenberg
from converters.markdown_role_markers import RoleMarkerError, expand_role_markers
from lint import lint_wp_html
from main import convert_file
from text_editor.markdown_linter import lint_markdown


def test_role_style_overrides_only_requested_defaults() -> None:
    save_file = convert_markdown_to_gutenberg(
        '@@@INFO(style="background-color:#AABBCC;padding:18px")\n説明\n@@@END'
    )
    assert "background-color:#AABBCC;" in save_file
    assert "padding:18px;" in save_file
    assert "color:#24445C;" in save_file
    assert "border-radius:10px;" in save_file


def test_empty_style_is_accepted_on_supported_marker_kinds() -> None:
    source = (
        '@@@INFO(style="")\n説明\n@@@END(style="")\n'
        '@@@TABLE(style="")\n| 項目 |\n| --- |\n| 値 |'
    )
    save_file = convert_markdown_to_gutenberg(source)
    assert "<table" in save_file
    assert "説明" in save_file


@pytest.mark.parametrize("marker", ["@@@TOC", '@@@TOC(style="")'])
def test_toc_shortcut_is_disabled(marker: str) -> None:
    with pytest.raises(RoleMarkerError, match="未対応のマーカー"):
        convert_markdown_to_gutenberg(f"{marker}\n## 見出し")


def test_role_border_style_and_width_keep_other_defaults() -> None:
    save_file = convert_markdown_to_gutenberg(
        '@@@INFO(style="border-style:dashed;border-width:2px;border-left-width:4px;'
        'line-height:1.8;font-size:inherit")\n説明\n@@@END'
    )
    assert "border-style:dashed;" in save_file
    assert "border-width:2px;\nborder-left-width:4px;" in save_file
    assert "color:#24445C;\nbackground-color:#E8F4FC;" in save_file


def test_table_style_and_following_paragraph_are_independent() -> None:
    load_file = (
        '@@@TABLE(style="out-border:2px solid #123456;in-border:1px solid #123456;'
        'tbody-stripe:#F8FFE6;column-2-background-color:#D7FEF8;column-2-font-weight:bold")\n'
        "| A | B |\n| --- | --- |\n| 1 | 2 |\n| 3 | **強調** |\n本文"
    )
    save_file = convert_markdown_to_gutenberg(load_file)
    assert "border:2px solid #123456;" in save_file
    assert "border:1px solid #123456;" in save_file
    assert "background-color:#F8FFE6;" in save_file
    assert "background-color:#D7FEF8;" in save_file
    assert "font-weight:bold;" in save_file
    assert "<strong>強調</strong>" in save_file
    assert "<p>本文</p>" in save_file
    assert not [issue for issue in lint_wp_html(save_file) if issue.level == "error"]


def test_plain_table_stops_at_next_unmarked_text_line() -> None:
    save_file = convert_markdown_to_gutenberg(
        "| A | B |\n| --- | --- |\n| 1 | 2 |\n本文"
    )
    assert "<p>本文</p>" in save_file
    assert "本文</td>" not in save_file


def test_one_column_styled_table_is_valid() -> None:
    save_file = convert_markdown_to_gutenberg(
        '@@@TABLE(style="tbody-stripe:#F8FFE6")\n| 項目 |\n| --- |\n| A |\n本文'
    )
    assert "<p>本文</p>" in save_file
    assert "<th " in save_file


def test_header_background_wins_over_column_background() -> None:
    save_file = convert_markdown_to_gutenberg(
        '@@@TABLE(style="header-background-color:#E8F4FC;column-1-background-color:#D7FEF8")\n'
        '| 項目 |\n| --- |\n| A |'
    )
    header = save_file.split("<th ", 1)[1].split("</th>", 1)[0]
    assert "background-color:#E8F4FC;" in header
    assert "background-color:#D7FEF8;" not in header


def test_table_cell_styles_use_one_value_per_property() -> None:
    """基本値と表の指定が重なってもCSSを重複出力しない。"""
    load_file = (
        '@@@TABLE(style="out-border:2px solid #8097A5;in-border:1px solid #CCD8DF;'
        'header-border:2px dashed #123456;header-font-weight:bold;'
        'header-background-color:#E8F4FC;tbody-stripe:#F8FFE6;'
        'cell-padding:5px 10px;column-1-background-color:#FFFFFF;'
        'column-1-font-weight:bold")\n'
        '| 用語 | 主な目的 |\n| --- | --- |\n'
        '| 同期 | 状態を一致させる |\n| バックアップ | 復元する |'
    )
    save_file = convert_markdown_to_gutenberg(load_file)
    cells = re.findall(r'<(?:th|td)\b[^>]*\bstyle="([^"]*)"', save_file)
    assert len(cells) == 6
    styles = []
    for cell in cells:
        declarations = [part.split(":", 1) for part in cell.split(";") if part]
        names = [name for name, _ in declarations]
        assert len(names) == len(set(names))
        styles.append(dict(declarations))
    assert styles[0]["border"] == "2px dashed #123456"
    assert styles[0]["background-color"] == "#E8F4FC"
    assert styles[1]["background-color"] == "#E8F4FC"
    assert styles[4]["background-color"] == "#FFFFFF"
    assert styles[5]["background-color"] == "#F8FFE6"
    assert styles[4]["font-weight"] == "bold"


@pytest.mark.parametrize(
    "marker",
    [
        '@@@INFO(style="padding:wrong")',
        '@@@INFO(style="unknown:1px")',
        '@@@INFO(style="padding:4px;padding:8px")',
        '@@@TABLE(style="tbody-stripe:red")',
        '@@@TABLE(style="column-N-background-color:#112233")',
    ],
)
def test_invalid_styles_have_line_numbers(marker: str) -> None:
    with pytest.raises(RoleMarkerError) as error:
        convert_markdown_to_gutenberg(
            marker + "\n| A | B |\n| --- | --- |\n本文\n@@@END"
        )
    assert error.value.line_number == 1


@pytest.mark.parametrize("role", list(markdown_role_markers_rules.ROLE_STYLES))
def test_each_role_uses_its_own_colors_and_html_block(role: str) -> None:
    color, background, font_size = markdown_role_markers_rules.ROLE_STYLES[role]
    save_file = convert_markdown_to_gutenberg(
        f"前の文章\n\n@@@{role}\n注意 **重要** と [資料](https://example.com)\n@@@END\n\n後の文章"
    )

    assert save_file.count("<!-- wp:html -->") == 1
    assert save_file.count('<div style="display:block;width:fit-content;') == 1
    for declaration in (
        "max-width:100%;",
        "box-sizing:border-box;",
        "margin:1.5em auto;",
        "text-align:left;",
        "overflow-wrap:anywhere;",
    ):
        assert declaration in save_file
    assert f"color:{color};background-color:{background};" in save_file
    assert (
        f"font-size:{font_size};" in save_file
        if font_size
        else "font-size:" not in save_file
    )
    assert "<strong>重要</strong>" in save_file
    assert 'href="https://example.com"' in save_file
    assert "@@@" not in save_file
    assert "<!-- wp:paragraph -->" in save_file
    frame = save_file.split("<!-- wp:html -->", 1)[1].split("<!-- /wp:html -->", 1)[0]
    assert "<p>" not in frame and "wp:paragraph" not in frame
    assert not [issue for issue in lint_wp_html(save_file) if issue.level == "error"]


def test_spacer_uses_existing_block() -> None:
    save_file = convert_markdown_to_gutenberg(
        "# 記事\n\n@@@\n\n## 章 {#section}\n\n本文"
    )
    assert '<!-- wp:spacer {"height":"25px"} -->' in save_file
    assert "@@@" not in save_file


def test_adjacent_markers_remain_blocks_without_blank_lines() -> None:
    load_file = (
        "# 記事\n@@@\n## 章\n本文1\n@@@\n本文2\n"
        "@@@INFO\n補足\n@@@END\n@@@\n次の段落"
    )

    save_file = convert_markdown_to_gutenberg(load_file)

    assert save_file.count('<!-- wp:spacer {"height":"25px"} -->') == 3
    assert "[spacer:25]" not in save_file
    assert "[wpconv-toc]" not in save_file
    assert '<h2 class="wp-block-heading"' in save_file
    assert "補足" in save_file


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
    ],
)
def test_invalid_marker_pair_reports_line(load_file: str, line_number: int) -> None:
    with pytest.raises(RoleMarkerError) as error:
        expand_role_markers(load_file)
    assert error.value.line_number == line_number
    assert any(
        issue.level == "error" and issue.line == line_number
        for issue in lint_markdown(load_file)
    )


def test_role_body_is_escaped_and_blank_line_becomes_breaks() -> None:
    save_file = convert_markdown_to_gutenberg("@@@BOX\n<unsafe>\n\n次の段落\n@@@END")
    assert "<unsafe>" not in save_file
    assert "&lt;unsafe&gt;" in save_file
    assert "次の段落" in save_file
    assert "\n<br><br>\n" in save_file
    assert "<p>" not in save_file


@pytest.mark.parametrize("role", list(markdown_role_markers_rules.ROLE_STYLES))
def test_callout_lines_have_no_paragraph_tags(role: str) -> None:
    save_file = convert_markdown_to_gutenberg(
        f"before\n@@@{role}\na\nb\nc\n\nd\n\n\ne\n@@@END\nafter"
    )
    frame = save_file.split("<!-- wp:html -->", 1)[1].split("<!-- /wp:html -->", 1)[0]
    assert "a<br>\nb<br>\nc\n<br><br>\nd\n<br><br><br>\ne" in frame
    assert "<p" not in frame and "wp:paragraph" not in frame
    assert save_file.count("<!-- wp:paragraph -->") == 2
    assert "<p>before</p>" in save_file and "<p>after</p>" in save_file


def test_callout_indent_transitions_keep_line_and_blank_line_breaks() -> None:
    save_file = convert_markdown_to_gutenberg(
        "@@@INFO\nstart\n  indented\n\nend\n@@@END"
    )
    assert "start\n<br>\n<span style=" in save_file
    assert "indented</span>\n<br><br>\nend" in save_file
    assert "<p" not in save_file


def test_callout_code_boundaries_do_not_add_text_breaks() -> None:
    save_file = convert_markdown_to_gutenberg(
        "@@@INFO\nstart\n\n```text\n  code\n```\n\nend\n@@@END"
    )
    assert "start\n<div style=" in save_file
    assert "  code</code></pre>\n</div>\nend" in save_file
    assert "<br>" not in save_file
    assert "<p>" not in save_file and "<p " not in save_file


def test_callout_separator_and_remaining_text_are_separate_blocks() -> None:
    save_file = convert_markdown_to_gutenberg(
        "before\n\n---\n\n@@@BOX\ninside\n@@@END\n\n***\n\nafter"
    )
    assert save_file.count("<!-- wp:separator -->") == 2
    assert save_file.count("<!-- wp:html -->") == 1
    assert save_file.count("<!-- wp:paragraph -->") == 2
    assert "<p>inside</p>" not in save_file
    assert not [issue for issue in lint_wp_html(save_file) if issue.level == "error"]


@pytest.mark.parametrize("role", list(markdown_role_markers_rules.ROLE_STYLES))
def test_role_can_mix_paragraphs_and_fenced_code(role: str) -> None:
    load_file = (
        f"@@@{role}\n説明 **重要**\n\n```sql\nSELECT\n  ID\n"
        "    post_title\n\tFROM wp_posts;\n\n-- コメント\n```\n\n結論\n@@@END"
    )
    save_file = convert_markdown_to_gutenberg(load_file)

    assert lint_markdown(load_file) == []
    assert save_file.count("<!-- wp:html -->") == 1
    assert "<!-- wp:code -->" not in save_file
    assert "説明 <strong>重要</strong>" in save_file
    assert '<div style="background-color:#f2f2f2;' in save_file
    assert 'class="language-sql" style=' in save_file
    assert (
        ">SELECT\n  ID\n    post_title\n\tFROM wp_posts;\n\n-- コメント</code>"
        in save_file
    )
    assert "結論" in save_file
    assert "white-space:pre" in save_file and "overflow-x:auto" in save_file


def test_standalone_sql_fence_uses_framed_html_and_keeps_code() -> None:
    load_file = (
        "```sql\nSELECT\t\t-- comment\n    ID, <tag> & value\nFROM wp_posts;\n```"
    )

    save_file = convert_markdown_to_gutenberg(load_file)

    assert save_file.count("<!-- wp:html -->") == 1
    assert "<!-- wp:code -->" not in save_file
    assert '<div style="background-color:#f2f2f2;border:1px solid #999999;' in save_file
    assert "font-size:18px;font-weight:700;line-height:1.7" in save_file
    assert "overflow-x:auto;white-space:pre" in save_file
    assert 'class="language-sql" style=' in save_file
    assert (
        "SELECT\t\t-- comment\n    ID, &lt;tag&gt; &amp; value\nFROM wp_posts;</code>"
        in save_file
    )
    assert not [issue for issue in lint_wp_html(save_file) if issue.level == "error"]


@pytest.mark.parametrize(
    "language", ["python", "javascript", "typescript", "html", "css"]
)
def test_role_code_preserves_literals_and_escapes_html(language: str) -> None:
    code = "# hash\n__name__ = '<tag> & value'\n@@@END\n---\n/* */ //\n&lt;b&gt;"
    load_file = f"@@@INFO\n```{language}\n{code}\n```\n@@@END"
    save_file = convert_markdown_to_gutenberg(load_file)

    assert f'class="language-{language}"' in save_file
    assert "# hash\n__name__ = '&lt;tag&gt; &amp; value'" in save_file
    assert "@@@END\n---\n/* */ //" in save_file
    assert "&lt;b&gt;" in save_file
    assert "<tag>" not in save_file
    assert save_file.count("<!-- /wp:html -->") == 1


def test_role_accepts_multiple_fences_and_plain_sql_as_paragraph() -> None:
    load_file = (
        "@@@INFO\nSELECT -- comment\n\n```sql\n  ID\n```\n"
        "```python\n\tprint('ok')\n```\n@@@END"
    )
    save_file = convert_markdown_to_gutenberg(load_file)

    assert "SELECT -- comment" in save_file
    assert save_file.count("<pre ") == 2
    assert "  ID</code>" in save_file
    assert "\tprint('ok')</code>" in save_file


def test_sql_comment_hyphens_survive_saved_html(tmp_path: Path) -> None:
    load_file_path = tmp_path / "sql.md"
    save_file_path = tmp_path / "sql.wp_html"
    load_file_path.write_text(
        "@@@INFO\nSELECT -- 今回の命令文\n    ID, -- 記事番号\n"
        "FROM wp_posts; -- 読み取り対象\n@@@END\n\n"
        "@@@INFO\n```sql\n-- ここからコメント\n"
        "SELECT ID FROM wp_posts; -- 行末コメント\n```\n@@@END",
        encoding="utf-8",
    )

    convert_file(load_file_path, save_file_path)
    save_file = save_file_path.read_text(encoding="utf-8")

    assert "SELECT -- 今回の命令文" in save_file
    assert "ID, -- 記事番号" in save_file
    assert "FROM wp_posts; -- 読み取り対象" in save_file
    assert "-- ここからコメント" in save_file
    assert "SELECT ID FROM wp_posts; -- 行末コメント" in save_file
    assert "–" not in save_file and "—" not in save_file


def test_role_code_can_contain_layout_delimiter_as_text() -> None:
    load_file = "@@@INFO\n```text\nline\n:::\nend\n```\n@@@END"
    save_file = convert_markdown_to_gutenberg(load_file)
    assert "line\n:::\nend</code>" in save_file
    assert save_file.count("<!-- wp:html -->") == 1


def test_role_supports_tilde_fence_and_plain_sql_without_fence() -> None:
    fenced = convert_markdown_to_gutenberg(
        "@@@INFO\n~~~sql\n\tSELECT\n  ID\n~~~\n@@@END"
    )
    plain = (
        "@@@INFO\n\nSELECT -- コメント\n\n    ID, -- 記事番号\n\nFROM wp_posts;\n@@@END"
    )
    assert 'class="language-sql" style=' in fenced
    assert ">\tSELECT\n  ID</code>" in fenced
    assert lint_markdown(plain) == []
    assert "SELECT -- コメント" in convert_markdown_to_gutenberg(plain)


@pytest.mark.parametrize(
    ("load_file", "line_number", "fragment"),
    [
        ("@@@INFO\n```sql\nSELECT\n@@@END", 2, "コードフェンスが閉じられていません"),
        ("@@@INFO\n```sql\nSELECT\n```", 1, "@@@END がありません"),
        ("@@@INFO\n```sql invalid\nSELECT\n```\n@@@END", 2, "言語指定が不正"),
        ("@@@INFO\n本文\n@@@WARNING\n@@@END", 3, "別のマーカー"),
    ],
)
def test_role_code_errors_have_line_and_repair_hint(
    load_file: str, line_number: int, fragment: str
) -> None:
    with pytest.raises(RoleMarkerError) as error:
        convert_markdown_to_gutenberg(load_file)
    assert error.value.line_number == line_number
    assert fragment in str(error.value)
    issues = lint_markdown(load_file)
    assert any(issue.level == "error" and issue.line == line_number for issue in issues)
    assert any(issue.hint for issue in issues if issue.line == line_number)
    if "コードフェンスが閉じられていません" in fragment:
        assert len([issue for issue in issues if issue.line == line_number]) == 1


def test_failed_role_parse_does_not_affect_next_conversion() -> None:
    with pytest.raises(RoleMarkerError):
        convert_markdown_to_gutenberg("@@@INFO\n```sql\nSELECT\n@@@END")
    save_file = convert_markdown_to_gutenberg("@@@INFO\n```sql\nSELECT\n```\n@@@END")
    assert 'class="language-sql" style=' in save_file
    assert ">SELECT</code>" in save_file


def test_deleting_both_fence_markers_leaves_valid_plain_text() -> None:
    load_file = "@@@INFO\nSELECT\n    ID\n@@@END"
    assert lint_markdown(load_file) == []
    save_file = convert_markdown_to_gutenberg(load_file)
    assert "SELECT" in save_file
    assert (
        'display:inline-block;padding-left:4ch;white-space:pre-wrap;">ID</span>'
        in save_file
    )


def test_unfenced_info_groups_indented_sql_from_report() -> None:
    load_file = (
        "@@@INFO\n\nSELECT\t\t\t-- 今回の命令文\n\n"
        "&#x20;   ID,\t\t-- 記事番号\n\n"
        "    post_title,\t-- 記事タイトル\n\n"
        "    post_date\t-- 投稿日時\n\n"
        "FROM wp_posts;\t-- 読み取り対象のテーブル\n\n@@@END"
    )
    save_file = convert_markdown_to_gutenberg(load_file)

    assert save_file.count("<!-- wp:html -->") == 1
    assert save_file.count("padding-left:4ch") == 1
    assert save_file.count('<div style="display:block;width:fit-content;') == 1
    assert (
        'display:inline-block;padding-left:4ch;white-space:pre-wrap;">'
        "ID,\t\t-- 記事番号<br><br>"
        "post_title,\t-- 記事タイトル<br><br>"
        "post_date\t-- 投稿日時</span>"
    ) in save_file
    assert "SELECT\t\t\t-- 今回の命令文" in save_file
    assert "FROM wp_posts;\t-- 読み取り対象のテーブル" in save_file
    assert not [issue for issue in lint_wp_html(save_file) if issue.level == "error"]


def test_unfenced_indent_groups_by_width_and_keeps_inline_markup() -> None:
    load_file = (
        "@@@ADVICE\n前文\n"
        "  [資料](https://example.com) & <tag>\n"
        "  **強調**\n"
        "    深い行\n"
        "\tタブ行\n"
        "後文\n@@@END"
    )
    save_file = convert_markdown_to_gutenberg(load_file)

    assert "前文" in save_file and "後文" in save_file
    assert save_file.count("padding-left:2ch") == 1
    assert save_file.count("padding-left:4ch") == 1
    assert 'href="https://example.com"' in save_file
    assert "&amp; &lt;tag&gt;<br><strong>強調</strong>" in save_file
    assert "深い行<br>タブ行" in save_file
    assert '</span>\n<br>\n<span style="display:inline-block;' in save_file
    assert "<tag>" not in save_file
    assert '<span style="display:block' not in save_file


def test_remaining_closing_fence_after_edit_reports_that_line() -> None:
    load_file = "@@@INFO\nSELECT\n```\n@@@END"
    with pytest.raises(RoleMarkerError) as error:
        convert_markdown_to_gutenberg(load_file)
    assert error.value.line_number == 3
    assert "コードフェンスが閉じられていません" in str(error.value)


def test_markdown_file_with_role_code_has_valid_wordpress_structure(
    tmp_path: Path,
) -> None:
    load_file_path = tmp_path / "regex_pad_draft.md"
    save_file_path = tmp_path / "regex_pad_draft.wp_html"
    load_file_path.write_text(
        "@@@INFO\n次のSQL\n\n```sql\nSELECT\n    ID\nFROM wp_posts;\n```\n@@@END",
        encoding="utf-8",
    )
    convert_file(load_file_path, save_file_path)
    save_file = save_file_path.read_text(encoding="utf-8")
    assert "SELECT\n    ID\nFROM wp_posts;" in save_file
    assert not [issue for issue in lint_wp_html(save_file) if issue.level == "error"]


def test_role_code_does_not_change_unrelated_markdown() -> None:
    load_file = (
        "# 見出し\n\n- 項目\n\n---\n\n"
        "| 項目 | 値 |\n|---|---|\n| A | B |\n\n"
        "```text\n  outside\n```\n\n@@@"
    )
    save_file = convert_markdown_to_gutenberg(load_file)
    assert "<!-- wp:heading" in save_file
    assert "<ul" in save_file and "<table" in save_file
    assert '<div style="background-color:#f2f2f2;' in save_file
    assert ">  outside</code></pre>" in save_file
    assert "<!-- wp:spacer" in save_file


def test_markdown_file_conversion_expands_markers(tmp_path: Path) -> None:
    load_file_path = tmp_path / "article.md"
    save_file_path = tmp_path / "article.wp_html"
    load_file_path.write_text(
        "@@@CAUTION\n公式情報を確認\n@@@END\n\n@@@", encoding="utf-8"
    )

    convert_file(load_file_path, save_file_path)

    save_file = save_file_path.read_text(encoding="utf-8")
    assert "background-color:#FFF0DB" in save_file
    assert "<!-- wp:spacer" in save_file
    assert "@@@" not in save_file
