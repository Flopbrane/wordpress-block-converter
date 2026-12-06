"""file_checkerの内容判定テストです。"""
#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

from file_checker import select_converter


def test_select_converter_keeps_existing_wp_html_even_if_extension_is_md() -> None:
    """拡張子がmdでも既存WP HTMLなら二重変換しないテストです。"""
    load_file = "<!-- wp:paragraph -->\n<p>本文です。</p>\n<!-- /wp:paragraph -->"

    converter = select_converter("sample.md", load_file)
    save_file = converter(load_file)

    assert save_file == load_file


def test_select_converter_converts_html_extension_even_when_wp_html_wrapper_exists() -> None:
    """HTMLソースはwp:html開始でも変換済み扱いせずコアブロックへ変換します。"""
    load_file = (
        "<!-- wp:html -->\n"
        "<h2>見出し</h2><p>本文です。</p>\n"
        "<!-- /wp:html -->"
    )

    converter = select_converter("sample.html", load_file)
    save_file = converter(load_file)

    assert '<!-- wp:heading {"level":2} -->' in save_file
    assert '<h2 class="wp-block-heading">見出し</h2>' in save_file
    assert "<!-- wp:paragraph -->" in save_file
    assert "<p>本文です。</p>" in save_file
    assert "<!-- wp:html -->" not in save_file


def test_select_converter_keeps_existing_wp_html_extension() -> None:
    """変換済みの.wp_htmlは従来どおりそのまま保持します。"""
    load_file = (
        "<!-- wp:html -->\n"
        "<h2>見出し</h2><p>本文です。</p>\n"
        "<!-- /wp:html -->"
    )

    converter = select_converter("sample.wp_html", load_file)
    save_file = converter(load_file)

    assert save_file == load_file


def test_select_converter_detects_markdown_heading_from_content() -> None:
    """拡張子がtxtでもMarkdown見出しならMarkdown変換するテストです。"""
    load_file = "# タイトル\n\n本文です。"

    converter = select_converter("sample.txt", load_file)
    save_file = converter(load_file)

    assert '<h1 class="wp-block-heading">タイトル</h1>' in save_file


def test_select_converter_detects_html_from_content() -> None:
    """拡張子がtxtでもHTMLタグならHTML変換するテストです。"""
    load_file = "<!DOCTYPE html>\n<html><body><p>本文です。</p></body></html>"

    converter = select_converter("sample.txt", load_file)
    save_file = converter(load_file)

    assert "<!-- wp:paragraph -->" in save_file
    assert "<p>本文です。</p>" in save_file


def test_select_converter_detects_json_before_html_tags_in_json_text() -> None:
    """JSON内にHTMLタグ風の文字があってもJSON変換するテストです。"""
    load_file = '{"title":"紹介","sections":[{"heading":"本文","text":"<p>説明</p>"}]}'

    converter = select_converter("sample.txt", load_file)
    save_file = converter(load_file)

    assert '<h1 class="wp-block-heading">紹介</h1>' in save_file
    assert "<!-- wp:html -->" not in save_file


def test_select_converter_detects_wp_txt_from_content() -> None:
    """拡張子がtxtでもWP-TXT記法ならWP-TXT変換するテストです。"""
    load_file = "【サービス紹介】\n\n本文です。"

    converter = select_converter("sample.txt", load_file)
    save_file = converter(load_file)

    assert '<h2 class="wp-block-heading">サービス紹介</h2>' in save_file


def test_select_converter_detects_english_wp_txt_from_content() -> None:
    """拡張子がtxtでも英語PRE-WP記法ならWP-TXT変換するテストです。"""
    load_file = "[Heading:Service]\n\nBody text."

    converter = select_converter("sample.txt", load_file)
    save_file = converter(load_file)

    assert '<h2 class="wp-block-heading">Service</h2>' in save_file
    assert "<p>Body text.</p>" in save_file


def test_select_converter_supports_prewp_txt_extension() -> None:
    """.prewp_txtをマーカー付き平文として認識するテストです。"""
    load_file = "【サービス紹介】\n\n本文です。"

    converter = select_converter("sample.prewp_txt", load_file)
    save_file = converter(load_file)

    assert '<h2 class="wp-block-heading">サービス紹介</h2>' in save_file


def test_select_converter_keeps_prewp_txt_as_marked_text_even_with_markdown_heading() -> None:
    """.prewp_txtではMarkdown風の見出しを自動推測しないテストです。"""
    load_file = "# タイトル\n\n本文です。"

    converter = select_converter("sample.prewp_txt", load_file)
    save_file = converter(load_file)

    assert '<h1 class="wp-block-heading">タイトル</h1>' not in save_file
    assert "<p># タイトル</p>" in save_file


def test_select_converter_detects_csv_from_content() -> None:
    """拡張子がtxtでもCSVらしければ表変換するテストです。"""
    load_file = "名前,価格\n商品A,1000"

    converter = select_converter("sample.txt", load_file)
    save_file = converter(load_file)

    assert "<!-- wp:html -->" in save_file
    assert ">名前</th>" in save_file
    assert ">商品A</td>" in save_file


def test_markdown_extension_keeps_table_separator_as_alignment() -> None:
    load_file = "| 左 | 右 |\n|:---|---:|\n| A | B |"

    converter = select_converter("table.md", load_file)
    save_file = converter(load_file)

    assert 'text-align:left;">A</td>' in save_file
    assert 'text-align:right;">B</td>' in save_file
    assert ">:---</td>" not in save_file
