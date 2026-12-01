"""main.pyの変換モードのテストです。"""
#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

from pathlib import Path
from unittest import TestCase

from converters.document_converter import (
    convert_pdf_to_gutenberg,
)
from main import convert_file, convert_text_content


def test_convert_file_applies_hi_security_mode(tmp_path: Path) -> None:
    """hi-securityのときだけ安全化フィルターを通すテストです。"""
    load_file_path = tmp_path / "sample.md"
    save_file_path = tmp_path / "sample_safe_wordpress.html"
    load_file_path.write_text(
        "# タイトル\n\nhttps://www.youtube.com/watch?v=abc",
        encoding="utf-8",
    )

    convert_file(load_file_path, save_file_path, mode="hi-security")

    save_file = save_file_path.read_text(encoding="utf-8")
    assert "<!-- wp:embed" not in save_file
    assert '<!-- wp:heading {"level":2} -->' in save_file
    assert '<h2 class="wp-block-heading">タイトル</h2>' in save_file
    assert '<a href="https://www.youtube.com/watch?v=abc">' in save_file


def test_convert_file_applies_high_security_mode_alias(tmp_path: Path) -> None:
    """high-securityでも安全化フィルターを通すテストです。"""
    load_file_path = tmp_path / "sample.md"
    save_file_path = tmp_path / "sample_safe_wordpress.html"
    load_file_path.write_text(
        "# タイトル\n\nhttps://www.youtube.com/watch?v=abc",
        encoding="utf-8",
    )

    convert_file(load_file_path, save_file_path, mode="high-security")

    save_file = save_file_path.read_text(encoding="utf-8")
    assert "<!-- wp:embed" not in save_file
    assert '<!-- wp:heading {"level":2} -->' in save_file
    assert '<h2 class="wp-block-heading">タイトル</h2>' in save_file


def test_convert_file_keeps_normal_mode_output(tmp_path: Path) -> None:
    """normalではHi-Securityフィルターを通さないテストです。"""
    load_file_path = tmp_path / "sample.md"
    save_file_path = tmp_path / "sample_wordpress.html"
    load_file_path.write_text(
        "# タイトル\n\nhttps://www.youtube.com/watch?v=abc",
        encoding="utf-8",
    )

    convert_file(load_file_path, save_file_path, mode="normal")

    save_file = save_file_path.read_text(encoding="utf-8")
    assert '<!-- wp:heading {"level":1} -->' in save_file
    assert '<h1 class="wp-block-heading">タイトル</h1>' in save_file
    assert "<!-- wp:embed" in save_file


def test_convert_file_keeps_normal_mode_without_rewrite_style(tmp_path: Path) -> None:
    """normalではrewrite_styleを通さないテストです。"""
    load_file_path = tmp_path / "sample.md"
    save_file_path = tmp_path / "sample_wordpress.html"
    load_file_path.write_text("paragraph の説明です。", encoding="utf-8")

    convert_file(load_file_path, save_file_path, mode="normal")

    save_file = save_file_path.read_text(encoding="utf-8")
    assert "<p>paragraph の説明です。</p>" in save_file
    assert "<code>paragraph</code>" not in save_file


def test_convert_file_keeps_existing_wp_html_from_md_file(tmp_path: Path) -> None:
    """md拡張子でも既存WP HTMLなら二重変換しないテストです。"""
    load_file_path = tmp_path / "already_converted.md"
    save_file_path = tmp_path / "already_converted.wp_html"
    load_file = "<!-- wp:paragraph -->\n<p>本文です。</p>\n<!-- /wp:paragraph -->"
    load_file_path.write_text(load_file, encoding="utf-8")

    convert_file(load_file_path, save_file_path, mode="normal")

    save_file = save_file_path.read_text(encoding="utf-8")
    assert save_file == load_file


def test_convert_file_converts_wp_html_wrapped_html_source(tmp_path: Path) -> None:
    """HTML拡張子ではwp:htmlラッパー内もコアブロックへ変換するテストです。"""
    load_file_path = tmp_path / "source.html"
    save_file_path = tmp_path / "source_wordpress.wp_html"
    load_file_path.write_text(
        "<!-- wp:html -->\n"
        "<h3>確認事項</h3><p>本文です。</p>\n"
        "<!-- /wp:html -->",
        encoding="utf-8",
    )

    convert_file(load_file_path, save_file_path, mode="normal")

    save_file = save_file_path.read_text(encoding="utf-8")
    assert '<!-- wp:heading {"level":3} -->' in save_file
    assert '<h3 class="wp-block-heading">確認事項</h3>' in save_file
    assert "<!-- wp:paragraph -->" in save_file
    assert "<p>本文です。</p>" in save_file
    assert "<!-- wp:html -->" not in save_file


def test_convert_file_applies_rewrite_style_to_middle_mode(tmp_path: Path) -> None:
    """middleではrewrite_styleを通すテストです。"""
    load_file_path = tmp_path / "sample.md"
    save_file_path = tmp_path / "sample_wordpress.html"
    load_file_path.write_text("paragraph の説明です。", encoding="utf-8")

    convert_file(load_file_path, save_file_path, mode="middle")

    save_file = save_file_path.read_text(encoding="utf-8")
    assert "<code>paragraph</code> の説明です。" in save_file


def test_convert_file_repair_mode_keeps_existing_wp_blocks(tmp_path: Path) -> None:
    """修復モードでは既存WPブロックを通常HTML変換しないテストです。"""
    load_file_path = tmp_path / "broken.wp_html"
    save_file_path = tmp_path / "broken_repair.wp_html"
    load_file_path.write_text(
        "<!-- wp:paragraph -->\n"
        "キャリカク岡山：F.K.\n"
        "<!-- /wp:paragraph -->\n",
        encoding="utf-8",
    )

    convert_file(load_file_path, save_file_path, mode="normal", repair_mode=True)

    save_file = save_file_path.read_text(encoding="utf-8")
    assert "<p>キャリカク岡山：F.K.</p>" in save_file
    assert "&lt;!-- wp:paragraph --&gt;" not in save_file


def test_pdf_converter_is_deferred() -> None:
    """PDF の変換は今回の対象外です。"""
    test_case = TestCase()
    with test_case.assertRaisesRegex(NotImplementedError, "PDF"):
        convert_pdf_to_gutenberg(Path("sample.pdf"))


def test_convert_file_supports_csv_table(tmp_path: Path) -> None:
    """CSVファイルをtableブロックへ変換するテストです。"""
    load_file_path = tmp_path / "sample.csv"
    save_file_path = tmp_path / "sample_wordpress.html"
    load_file_path.write_text("名前,価格\n商品A,1000", encoding="utf-8")

    convert_file(load_file_path, save_file_path)

    save_file = save_file_path.read_text(encoding="utf-8")
    assert "<!-- wp:table -->" in save_file
    assert "<th>名前</th>" in save_file
    assert "<td>商品A</td>" in save_file


def test_convert_file_supports_json_sections(tmp_path: Path) -> None:
    """JSONファイルを見出し・段落ブロックへ変換するテストです。"""
    load_file_path = tmp_path / "sample.json"
    save_file_path = tmp_path / "sample_wordpress.html"
    load_file_path.write_text(
        '{"title":"サービス紹介","sections":[{"heading":"強み","text":"本文です。"}]}',
        encoding="utf-8",
    )

    convert_file(load_file_path, save_file_path)

    save_file = save_file_path.read_text(encoding="utf-8")
    assert '<h1 class="wp-block-heading">サービス紹介</h1>' in save_file
    assert '<h2 class="wp-block-heading">強み</h2>' in save_file
    assert "<p>本文です。</p>" in save_file


def test_convert_file_supports_wp_txt(tmp_path: Path) -> None:
    """WP-TXTファイルを見出し・リストへ変換するテストです。"""
    load_file_path = tmp_path / "sample.wp_txt"
    save_file_path = tmp_path / "sample_wordpress.html"
    load_file_path.write_text(
        "【サービス紹介】\n\n"
        "本文です。\n\n"
        "・相談\n"
        "・制作\n",
        encoding="utf-8",
    )

    convert_file(load_file_path, save_file_path)

    save_file = save_file_path.read_text(encoding="utf-8")
    assert '<h2 class="wp-block-heading">サービス紹介</h2>' in save_file
    assert "<p>本文です。</p>" in save_file
    assert "<li>相談</li>" in save_file


def test_convert_file_supports_prewp_txt(tmp_path: Path) -> None:
    """.prewp_txtファイルをマーカー付き平文として変換するテストです。"""
    load_file_path = tmp_path / "sample.prewp_txt"
    save_file_path = tmp_path / "sample_wordpress.html"
    load_file_path.write_text("【サービス紹介】\n\n本文です。", encoding="utf-8")

    convert_file(load_file_path, save_file_path)

    save_file = save_file_path.read_text(encoding="utf-8")
    assert '<h2 class="wp-block-heading">サービス紹介</h2>' in save_file
    assert "<p>本文です。</p>" in save_file


def test_convert_file_prewp_txt_prefers_prewp_parser_for_explicit_paragraph(
    tmp_path: Path,
) -> None:
    """prewp_txtではWPコメント風の明示段落もPRE-WPとして変換するテストです。"""
    load_file_path = tmp_path / "sample.prewp_txt"
    save_file_path = tmp_path / "sample_wordpress.html"
    load_file_path.write_text(
        "<!-- wp:paragraph -->\n"
        "1行目です。\n\n"
        "2行目です。\n"
        "<!-- /wp:paragraph -->",
        encoding="utf-8",
    )

    convert_file(load_file_path, save_file_path)

    save_file = save_file_path.read_text(encoding="utf-8")
    assert "<p>1行目です。<br><br>2行目です。</p>" in save_file


def test_convert_text_content_supports_prewp_without_file_save() -> None:
    """保存前のPRE-WP文字列をファイルI/Oなしで変換するテストです。"""
    load_file = "[コード]\nprint(\"hello\")\n[/コード]"

    save_file = convert_text_content(load_file, "article.prewp_txt")

    assert "<!-- wp:code -->" in save_file
    assert 'print("hello")' in save_file
    assert "<!-- /wp:code -->" in save_file


def test_convert_file_keeps_txt_conversion_as_plain_paragraphs(tmp_path: Path) -> None:
    """.txtの既存変換を壊さないテストです。"""
    load_file_path = tmp_path / "sample.txt"
    save_file_path = tmp_path / "sample_wordpress.html"
    load_file_path.write_text("これは1つ目の段落です。\n\nこれは2つ目の段落です。", encoding="utf-8")

    convert_file(load_file_path, save_file_path)

    save_file = save_file_path.read_text(encoding="utf-8")
    assert "<p>これは1つ目の段落です。</p>" in save_file
    assert "<p>これは2つ目の段落です。</p>" in save_file


def test_convert_file_applies_office_mode_like_hi_security(tmp_path: Path) -> None:
    """office modeで事業所WP向け安全化フィルターを通すテストです。"""
    load_file_path = tmp_path / "office.md"
    save_file_path = tmp_path / "office_wordpress.html"
    load_file_path.write_text(
        "# 大きな区切り\n\n"
        "通常本文です。 \\\\ 明示改行です。\n\n"
        "HTMLでは `<h2>見出し</h2>` のように書きます。\n\n"
        "| 項目 | 説明 |\n"
        "|---|---|\n"
        "| h2 | 大きな区切り |\n",
        encoding="utf-8",
    )

    convert_file(load_file_path, save_file_path, mode="office")

    save_file = save_file_path.read_text(encoding="utf-8")
    assert '<!-- wp:heading {"level":2} -->' in save_file
    assert '<h2 class="wp-block-heading">大きな区切り</h2>' in save_file
    assert "<!-- wp:paragraph -->" in save_file
    assert "通常本文です。 <br><br> 明示改行です。" in save_file
    assert "<code>&lt;h2&gt;見出し&lt;/h2&gt;</code>" in save_file
    assert "<!-- wp:table -->" in save_file
    assert '<figure class="wp-block-table">' in save_file


def test_convert_file_applies_middle_mode_like_office(tmp_path: Path) -> None:
    """middle modeでも事業所WP向け安全化フィルターを通すテストです。"""
    load_file_path = tmp_path / "middle.md"
    save_file_path = tmp_path / "middle_wordpress.html"
    load_file_path.write_text(
        "# 大きな区切り\n\n"
        "本文です。\n",
        encoding="utf-8",
    )

    convert_file(load_file_path, save_file_path, mode="middle")

    save_file = save_file_path.read_text(encoding="utf-8")
    assert '<!-- wp:heading {"level":2} -->' in save_file
    assert '<h2 class="wp-block-heading">大きな区切り</h2>' in save_file
    assert "<!-- wp:paragraph -->" in save_file


def test_convert_file_middle_mode_keeps_html_unordered_list_as_list_block(
    tmp_path: Path,
) -> None:
    """middle modeでもHTMLのul/liをWordPress listブロックとして残すテストです。"""
    load_file_path = tmp_path / "list.html"
    save_file_path = tmp_path / "list_wordpress.html"
    load_file_path.write_text("<ul><li>りんご</li><li>みかん</li></ul>", encoding="utf-8")

    convert_file(load_file_path, save_file_path, mode="middle")

    save_file = save_file_path.read_text(encoding="utf-8")
    assert "<!-- wp:list -->" in save_file
    assert '<ul class="wp-block-list">' in save_file
    assert "<!-- wp:list-item -->" in save_file
    assert "<li>りんご</li>" in save_file
    assert "<li>みかん</li>" in save_file
    assert "<!-- /wp:list-item -->" in save_file
    assert "<!-- /wp:list -->" in save_file


def test_convert_file_middle_mode_keeps_html_ordered_list_as_list_block(
    tmp_path: Path,
) -> None:
    """middle modeでもHTMLのol/liをWordPress ordered listブロックとして残すテストです。"""
    load_file_path = tmp_path / "ordered.html"
    save_file_path = tmp_path / "ordered_wordpress.html"
    load_file_path.write_text("<ol><li>最初</li><li>次</li></ol>", encoding="utf-8")

    convert_file(load_file_path, save_file_path, mode="middle")

    save_file = save_file_path.read_text(encoding="utf-8")
    assert '<!-- wp:list {"ordered":true} -->' in save_file
    assert '<ol class="wp-block-list">' in save_file
    assert "<!-- wp:list-item -->" in save_file
    assert "<li>最初</li>" in save_file
    assert "<li>次</li>" in save_file
    assert "<!-- /wp:list-item -->" in save_file
    assert "<!-- /wp:list -->" in save_file


def test_convert_file_office_mode_removes_dangerous_html(tmp_path: Path) -> None:
    """office modeで危険タグや危険属性を除去するテストです。"""
    load_file_path = tmp_path / "danger.html"
    save_file_path = tmp_path / "danger_wordpress.html"
    load_file_path.write_text(
        '<p onclick="alert(1)">本文<a href="javascript:alert(1)">危険</a></p>'
        "<script>alert(1)</script>"
        "<iframe src=\"https://example.com\"></iframe>"
        "<style>p{color:red}</style>",
        encoding="utf-8",
    )

    convert_file(load_file_path, save_file_path, mode="office")

    save_file = save_file_path.read_text(encoding="utf-8")
    assert "onclick=" not in save_file
    assert "javascript:" not in save_file
    assert "<script" not in save_file
    assert "<iframe" not in save_file
    assert "<style" not in save_file
    assert "alert(1)" not in save_file
def test_page_jump_survives_all_conversion_modes() -> None:
    from lint import lint_wp_html
    from main import convert_text_content

    load_file = "[案内へ](#section)\n\n## 案内 {#section}\n\n本文 {#body}"
    for mode in ("normal", "middle", "high-security", "office"):
        save_file = convert_text_content(load_file, "article.md", mode=mode)
        assert '<a href="#section">案内へ</a>' in save_file
        assert 'id="section"' in save_file
        assert 'id="body"' in save_file
        assert '"anchor":"section"' in save_file
        assert '"anchor":"body"' in save_file
        assert not [issue for issue in lint_wp_html(save_file) if issue.level == "error"]


def test_inline_html_anchor_target_survives_office_mode() -> None:
    from main import convert_text_content

    save_file = convert_text_content(
        '<p>前<a id="point">ここ</a>後</p>', "article.html", mode="office"
    )

    assert '<a id="point">ここ</a>' in save_file


def test_generated_toc_links_survive_safe_conversion_modes() -> None:
    from lint import lint_wp_html
    from main import convert_text_content

    load_file = "## 目次\n[wpconv-toc]\n\n## 1. 案内\n\n本文"
    for mode in ("normal", "middle", "high-security", "office"):
        save_file = convert_text_content(load_file, "article.md", mode=mode)
        assert '<a href="#section-1">1. 案内</a>' in save_file
        assert 'id="section-1"' in save_file
        assert not [issue for issue in lint_wp_html(save_file) if issue.level == "error"]
