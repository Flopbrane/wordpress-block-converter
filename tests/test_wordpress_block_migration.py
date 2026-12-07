"""既存のWordPress HTMLからカスタムHTMLへ移行する経路のテストです。"""
from __future__ import annotations

from converters.wordpress_block_migration import migrate_existing_wordpress_blocks
from file_checker import select_converter
from lint import lint_wp_html
from main import convert_file


def test_existing_wordpress_article_migrates_only_list_table_and_styled_frame() -> None:
    load_file = (
        "<!-- wp:paragraph -->\n<p>本文</p>\n<!-- /wp:paragraph -->\n"
        '<!-- wp:list {"ordered":true} -->\n'
        '<ol class="wp-block-list"><!-- wp:list-item --><li><strong>項目</strong></li>'
        '<!-- /wp:list-item --></ol>\n<!-- /wp:list -->\n'
        '<!-- wp:table {"hasFixedLayout":false} -->\n'
        '<figure class="wp-block-table"><table><tbody><tr><td style="color:red">A</td>'
        '</tr></tbody></table></figure>\n<!-- /wp:table -->\n'
        '<!-- wp:group {"layout":{"type":"constrained"}} -->\n'
        '<div class="wp-block-group" style="border:1px solid #555;padding:12px">'
        '<!-- wp:paragraph --><p>囲み記事</p><!-- /wp:paragraph -->'
        '</div>\n<!-- /wp:group -->'
    )

    save_file = select_converter("article.wp_html", load_file)(load_file)

    assert save_file.count("<!-- wp:html -->") == 3
    assert save_file.count("<!-- /wp:html -->") == 3
    assert "<!-- wp:list" not in save_file
    assert "<!-- wp:table" not in save_file
    assert "<!-- wp:group" not in save_file
    assert "<!-- wp:list-item" not in save_file
    assert "<!-- wp:paragraph -->\n<p>本文</p>\n<!-- /wp:paragraph -->" in save_file
    assert '<td style="color:red">A</td>' in save_file
    assert '<div class="wp-block-group" style="border:1px solid #555;padding:12px">' in save_file
    assert "<p>囲み記事</p>" in save_file
    assert not [issue for issue in lint_wp_html(save_file) if issue.level == "error"]


def test_nested_list_inside_frame_becomes_one_custom_html_block() -> None:
    load_file = (
        '<!-- wp:group --><div style="background-color:#eef">'
        '<!-- wp:list --><ul><li>A</li></ul><!-- /wp:list -->'
        '</div><!-- /wp:group -->'
    )
    save_file = migrate_existing_wordpress_blocks(load_file)

    assert save_file.count("<!-- wp:html -->") == 1
    assert "<!-- wp:list" not in save_file
    assert "<!-- wp:group" not in save_file
    assert '<div style="background-color:#eef"><ul><li>A</li></ul></div>' in save_file


def test_unstyled_or_dynamic_group_is_preserved() -> None:
    unstyled = '<!-- wp:group --><div class="wp-block-group"><p>A</p></div><!-- /wp:group -->'
    dynamic = (
        '<!-- wp:group --><div style="border:1px solid red">'
        '<!-- wp:latest-posts /--></div><!-- /wp:group -->'
    )
    assert migrate_existing_wordpress_blocks(unstyled) == unstyled
    assert migrate_existing_wordpress_blocks(dynamic) == dynamic


def test_existing_custom_html_and_unmatched_block_are_not_rewrapped() -> None:
    custom_html = '<!-- wp:html --><ul><li>A</li></ul><!-- /wp:html -->'
    broken = '<!-- wp:list --><ul><li>B</li></ul>'
    assert migrate_existing_wordpress_blocks(custom_html) == custom_html
    assert migrate_existing_wordpress_blocks(broken) == broken


def test_existing_wordpress_html_in_markdown_extension_also_migrates() -> None:
    load_file = '<!-- wp:list --><ul><li>A</li></ul><!-- /wp:list -->'
    save_file = select_converter("article.md", load_file)(load_file)
    assert save_file == '<!-- wp:html -->\n<ul><li>A</li></ul>\n<!-- /wp:html -->'


def test_convert_file_migrates_existing_wordpress_html_without_changing_other_blocks(tmp_path) -> None:
    load_file_path = tmp_path / "article.wp_html"
    save_file_path = tmp_path / "article_converted.wp_html"
    load_file_path.write_text(
        '<!-- wp:heading {"level":2} -->\n<h2 class="wp-block-heading">見出し</h2>\n'
        '<!-- /wp:heading -->\n'
        '<!-- wp:list --><ul><li>A</li></ul><!-- /wp:list -->',
        encoding="utf-8",
    )

    convert_file(load_file_path, save_file_path)

    save_file = save_file_path.read_text(encoding="utf-8")
    assert '<!-- wp:heading {"level":2} -->' in save_file
    assert '<!-- wp:html -->\n<ul><li>A</li></ul>\n<!-- /wp:html -->' in save_file
    assert "<!-- wp:list" not in save_file
