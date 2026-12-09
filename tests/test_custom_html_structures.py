"""表・リスト・囲み枠のCustom HTML出力を確認します。"""
from __future__ import annotations

from pathlib import Path

from converters.hi_security_filter import apply_hi_security_filter
from converters.html_converter import convert_html_to_gutenberg
from converters.markdown_converter import convert_markdown_to_gutenberg
from converters.wp_txt_converter import convert_wp_txt_to_gutenberg
from lint import lint_wp_html
from main import convert_file


def test_markdown_table_keeps_alignments_formatting_links_and_empty_cell() -> None:
    load_file = (
        "| 左 | 中央 | 右 | 空欄 |\n"
        "|:---|:---:|---:|---|\n"
        "| **強調** | [資料](https://example.com/) | `code` |  |"
    )
    save_file = convert_markdown_to_gutenberg(load_file)

    assert save_file.count("<!-- wp:html -->") == 1
    assert "<!-- wp:table" not in save_file
    assert "<figure" in save_file and "<thead>" in save_file and "<tbody>" in save_file
    assert 'data-align="left"' in save_file
    assert 'data-align="center"' in save_file
    assert 'data-align="right"' in save_file
    assert "<strong>強調</strong>" in save_file
    assert '<a href="https://example.com/">資料</a>' in save_file
    assert "<code>code</code>" in save_file
    assert '"></td>' in save_file
    assert 'overflow-x:hidden' in save_file
    assert 'text-align:center;' in save_file
    assert 'text-align:right;' in save_file
    assert not [issue for issue in lint_wp_html(save_file) if issue.level == "error"]


def test_multiple_tables_and_existing_html_block_are_separate() -> None:
    load_file = (
        "| A | 値 |\n|---|---|\n| 1 | 一 |\n\n"
        ":::html\n<div class=\"note\">既存</div>\n:::\n\n"
        "| B | 値 |\n|---|---|\n| 2 | 二 |"
    )
    save_file = convert_markdown_to_gutenberg(load_file)

    assert save_file.count("<!-- wp:html -->") == 3
    assert save_file.count("<!-- /wp:html -->") == 3
    assert save_file.count('<figure class="wp-block-table" style="margin:0;width:auto;max-width:100%;">') == 2
    assert "<!-- wp:table" not in save_file


def test_markdown_table_pads_short_rows_and_escapes_special_text() -> None:
    load_file = (
        "| 項目 | 内容 | 備考 |\n"
        "|---|---|---|\n"
        "| A\\|B | `x < y & z` |\n"
        "| 次 | **強調** | [参照](https://example.com/?a=1&b=2) |"
    )
    save_file = convert_markdown_to_gutenberg(load_file)

    assert save_file.count("<th ") == 3
    assert save_file.count("<td ") == 6
    assert ">A|B</td>" in save_file
    assert "<code>x &lt; y &amp; z</code>" in save_file
    assert "<strong>強調</strong>" in save_file
    assert '<a href="https://example.com/?a=1&amp;b=2">参照</a>' in save_file
    assert '"></td>' in save_file
    assert not [issue for issue in lint_wp_html(save_file) if issue.level == "error"]


def test_html_table_preserves_classes_styles_caption_and_cell_markup() -> None:
    load_file = (
        '<figure class="wp-block-table custom" style="margin:2em">'
        '<table class="comparison"><thead><tr><th scope="col">種類</th></tr></thead>'
        '<tbody><tr style="background:#fff"><td data-align="center" '
        'style="color:#123"><strong>A</strong> '
        '<a href="https://example.com/">詳細</a></td></tr></tbody></table>'
        '<figcaption>比較表</figcaption></figure>'
    )
    save_file = convert_html_to_gutenberg(load_file)

    assert save_file == f"<!-- wp:html -->\n{load_file}\n<!-- /wp:html -->"
    assert "<!-- wp:table" not in save_file


def test_existing_custom_html_table_is_not_wrapped_twice() -> None:
    load_file = "<!-- wp:html -->\n<figure><table><tr><td>A</td></tr></table></figure>\n<!-- /wp:html -->"
    assert convert_html_to_gutenberg(load_file) == load_file


def test_lists_are_custom_html_and_keep_original_html_attributes() -> None:
    markdown = convert_markdown_to_gutenberg("- **強調**\n- [資料](https://example.com/)")
    html = convert_html_to_gutenberg(
        '<ol class="steps" style="color:#123"><li data-level="1"><strong>A</strong></li></ol>'
    )

    assert markdown.count("<!-- wp:html -->") == 1
    assert "<strong>強調</strong>" in markdown
    assert '<a href="https://example.com/">資料</a>' in markdown
    assert "<!-- wp:list" not in markdown
    assert '<ol class="steps" style="color:#123">' in html
    assert '<li data-level="1"><strong>A</strong></li>' in html
    assert "<!-- wp:list" not in html


def test_frames_remain_single_custom_html_blocks() -> None:
    from_markdown = convert_markdown_to_gutenberg("@@@BOX\n囲み文\n@@@END")
    from_wp_txt = convert_wp_txt_to_gutenberg("[Box]\n囲み文\n[/Box]")

    for save_file in (from_markdown, from_wp_txt):
        assert save_file.count("<!-- wp:html -->") == 1
        assert save_file.count("<!-- /wp:html -->") == 1
        assert "<!-- wp:group" not in save_file
        assert "<div" in save_file


def test_regex_pad_edited_markdown_file_uses_custom_blocks(tmp_path: Path) -> None:
    """Regex-Padが保存する通常のMarkdownを入力として扱います。"""
    load_file_path = tmp_path / "draft.md"
    save_file_path = tmp_path / "draft.wp_html"
    load_file_path.write_text("@@@BOX\n案内\n@@@END\n\n- 一\n- 二\n\n| 項目 | 値 |\n|---|---|\n| A | B |", encoding="utf-8")

    convert_file(load_file_path, save_file_path)

    save_file = save_file_path.read_text(encoding="utf-8")
    assert save_file.count("<!-- wp:html -->") == 3
    assert "<!-- wp:list" not in save_file
    assert "<!-- wp:table" not in save_file


def test_security_filter_keeps_structural_html_blocks_after_sanitizing() -> None:
    load_file = (
        '<!-- wp:html --><figure><table style="color:red"><tbody><tr><td>A</td>'
        '</tr></tbody></table></figure><!-- /wp:html -->'
        '<!-- wp:html --><ul><li>安全</li></ul><script>alert(1)</script><!-- /wp:html -->'
    )
    save_file = apply_hi_security_filter(load_file)

    assert save_file.count("<!-- wp:html -->") == 2
    assert save_file.count("<!-- /wp:html -->") == 2
    assert "<table>" in save_file and "<ul>" in save_file
    assert "style=" not in save_file
    assert "<script" not in save_file
    assert "alert(1)" not in save_file
