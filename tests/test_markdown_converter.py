"""Markdown converterのテストです。"""
#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

import re
from html import unescape

from converters.markdown_converter import convert_markdown_to_gutenberg
from main import convert_text_content


def test_mermaid_diagrams_share_one_loader_and_keep_source(monkeypatch) -> None:
    monkeypatch.setattr("converters.markdown_it_converter.visual_options", lambda: {"allow_external_scripts": True})
    diagram = (
        'flowchart TD\n\n  P["記事の表"] --> Q["公開済みの記事を選び、名前を調べる"]\n\n'
        '  U["投稿者の表"] --> Q\n\n  Q --> R["記事タイトルと投稿者名の一覧"]'
    )
    sequence = "sequenceDiagram\n  Alice->>Bob: Hello"
    load_file = (
        f"```mermaid\n{diagram}\n```\n\n"
        f"@@@INFO\n~~~Mermaid\n{sequence}\n~~~\n@@@END\n\n"
        "```python\nprint('hello')\n```"
    )

    save_file = convert_markdown_to_gutenberg(load_file)
    sources = re.findall(
        r'<pre class="wpconv-mermaid"[^>]*>(.*?)</pre>', save_file, re.DOTALL
    )
    assert [unescape(source) for source in sources] == [diagram, sequence]
    assert save_file.count('<script type="module">') == 1
    assert 'class="language-python"' in save_file


def test_mermaid_source_remains_in_safe_mode_without_scripts() -> None:
    save_file = convert_text_content(
        "```mermaid\nflowchart TD\n  A --> B\n```", "article.md", mode="high-security"
    )

    assert "flowchart TD\n  A --&gt; B" in save_file
    assert "<script" not in save_file and "cdn.jsdelivr.net" not in save_file


def test_visual_fences_keep_sources_and_share_the_map_loader(monkeypatch) -> None:
    monkeypatch.setattr("converters.markdown_it_converter.visual_options", lambda: {"allow_external_scripts": True})
    diagrams = {
        "svg": '<svg xmlns="http://www.w3.org/2000/svg"><title>円 &amp; 図</title><circle r="5"/></svg>',
        "geojson": '{"type":"Point","coordinates":[133.92,34.66]}',
        "topojson": '{"type":"Topology","objects":{"point":{"type":"Point","coordinates":[0,0]}},"arcs":[]}',
        "stl": "solid demo\nfacet normal 0 0 1\nouter loop\nvertex 0 0 0\nvertex 1 0 0\nvertex 0 1 0\nendloop\nendfacet\nendsolid demo",
    }
    load_file = "\n\n".join(f"```{name}\n{source}\n```" for name, source in diagrams.items())

    save_file = convert_text_content(load_file, "diagrams.md")
    sources = re.findall(r'<pre class="wpconv-([^\"]+)"[^>]*>(.*?)</pre>', save_file, re.DOTALL)
    assert {name: unescape(source) for name, source in sources} == diagrams
    assert "<svg xmlns=" not in save_file
    assert save_file.count('<script type="module">') == 3
    assert save_file.count("d3-geo@") == 1

    safe_file = convert_text_content(load_file, "diagrams.md", mode="high-security")
    assert "<script" not in safe_file
    assert "&lt;svg xmlns=" in safe_file and "solid demo" in safe_file


def test_inline_word_target_uses_custom_html_and_keeps_exact_position() -> None:
    load_file = "[ここへ](#point)\n\n前の文と[対象語]{#point}と後の文"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert '<a href="#point">ここへ</a>' in save_file
    assert "<!-- wp:html -->" in save_file
    assert '<p>前の文と<a id="point">対象語</a>と後の文</p>' in save_file


def test_reference_links_resolve_in_paragraph_and_list_but_not_code() -> None:
    load_file = (
        "[案内][ref]と[別名][]\n\n"
        "- [一覧][ref]\n\n"
        "```md\n[そのまま][ref]\n```\n\n"
        "[ref]: https://example.com/guide\n"
        "[別名]: #section"
    )

    save_file = convert_markdown_to_gutenberg(load_file)

    assert '<a href="https://example.com/guide">案内</a>' in save_file
    assert '<a href="#section">別名</a>' in save_file
    assert '<li><a href="https://example.com/guide">一覧</a></li>' in save_file
    assert "[そのまま][ref]" in save_file
    assert "[ref]:" not in save_file


def test_link_title_and_parenthesized_url_are_preserved() -> None:
    load_file = '[資料](https://example.com/a_(b) "説明 & 注意")'

    save_file = convert_markdown_to_gutenberg(load_file)

    assert '<a href="https://example.com/a_(b)" title="説明 &amp; 注意">資料</a>' in save_file
    assert "[資料](" not in save_file


def test_relative_image_becomes_image_block_without_file_url() -> None:
    save_file = convert_markdown_to_gutenberg("![写真](images/photo.png)")

    assert '<!-- wp:image {"url":"images/photo.png","alt":"写真"} -->' in save_file
    assert '<img src="images/photo.png" alt="写真"/>' in save_file
    assert "file:///" not in save_file


def test_image_in_paragraph_stays_an_image_not_a_linked_url_fragment() -> None:
    save_file = convert_markdown_to_gutenberg("前に![写真](images/photo.png)を置く")

    assert "<!-- wp:html -->" in save_file
    assert '<p>前に<img src="images/photo.png" alt="写真"/>を置く</p>' in save_file
    assert "![写真](<a" not in save_file


def test_unsafe_image_url_is_not_converted() -> None:
    save_file = convert_markdown_to_gutenberg("![危険](javascript:alert)")

    assert "<!-- wp:image" not in save_file
    assert "![危険](javascript:alert)" in save_file


def test_nested_mixed_list_keeps_child_inside_parent() -> None:
    load_file = "- 親\n  1. 子A\n  2. 子B\n- 次"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert "<!-- wp:html -->" in save_file
    assert "<ul><li>親<ol><li>子A</li><li>子B</li></ol></li><li>次</li></ul>" in save_file
    assert "<!-- wp:list -->" not in save_file


def test_markdown_table_alignment_uses_cell_css() -> None:
    load_file = "| 左 | 中 | 右 |\n|:---|:---:|---:|\n| A | B | C |"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert 'data-align="left" style="' in save_file
    assert 'data-align="center" style="' in save_file
    assert 'data-align="right" style="' in save_file
    assert 'text-align:left;">A</td>' in save_file
    assert 'text-align:center;">B</td>' in save_file
    assert 'text-align:right;">C</td>' in save_file


def test_tilde_fence_keeps_markdown_inside_code() -> None:
    load_file = "~~~python\n## 見出しではない\n```\n~~~\n\n本文"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert '<div style="background-color:#f2f2f2;' in save_file
    assert "## 見出しではない" in save_file
    assert "<!-- wp:heading" not in save_file
    assert "<p>本文</p>" in save_file


def test_explicit_html_region_is_custom_html_and_other_raw_html_is_escaped() -> None:
    load_file = ":::html\n<div id=\"notice\">案内</div>\n:::\n\n<p>通常の記述</p>"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert "<!-- wp:html -->\n<div id=\"notice\">案内</div>\n<!-- /wp:html -->" in save_file
    assert "&lt;p&gt;通常の記述&lt;/p&gt;" in save_file


def test_toc_builds_links_and_unique_heading_ids_from_article_headings() -> None:
    load_file = (
        "## 目次\n[wpconv-toc]\n\n"
        "# 1. 建築CAD検定では何をするの？\n\n"
        "## 2-1. 級別の試験内容 {#grades}\n\n"
        "## まとめ\n\n"
        "## まとめ"
    )

    save_file = convert_markdown_to_gutenberg(load_file)

    assert '<a href="#section-1">1. 建築CAD検定では何をするの？</a>' in save_file
    assert '<a href="#grades">2-1. 級別の試験内容</a>' in save_file
    assert '<a href="#section-2">まとめ</a>' in save_file
    assert '<a href="#section-3">まとめ</a>' in save_file
    assert 'id="section-1"' in save_file
    assert 'id="grades"' in save_file
    assert 'id="section-2"' in save_file
    assert 'id="section-3"' in save_file
    assert "[wpconv-toc]" not in save_file


def test_strikethrough_is_last_inline_format_and_skips_inline_code() -> None:
    save_file = convert_markdown_to_gutenberg("~~古い説明~~ と `~~コード~~`")

    assert "<s>古い説明</s>" in save_file
    assert "<code>~~コード~~</code>" in save_file
    assert "<s>コード</s>" not in save_file


def test_cad_article_toc_covers_numbered_and_unnumbered_headings() -> None:
    headings = [
        "1. 建築CAD検定では何をするの？",
        "2. 建築CAD検定の級別と試験範囲",
        "2-1.級別の試験内容・合格基準一覧",
        "2-2. 4級：建築CADの入門レベル",
        "2-3. 3級：建築CADの基礎技術レベル",
        "2-4. 准2級：実務に近い建築図面のトレース",
        "2-5. 2級：建築知識を活用した作図技術",
        "2-6. 准1級：高度な作図技術と総合的な判断力",
        "3. 初めてなら、どの級から考える？",
        "4. どのように学び始めるとよい？",
        "4-1. 建築図面の基本を学ぶ",
        "4-2. CADソフトの基本操作を覚える",
        "4-3. 検定の出題例を参考に作図する",
        "4-4. 建築に関する知識を深める",
        "まとめ",
        "受験を検討する際の注意事項",
        "関連団体・公式参考資料",
    ]
    load_file = "## 目次\n[wpconv-toc]\n\n" + "\n\n".join(
        f"## {heading}" for heading in headings
    )

    save_file = convert_markdown_to_gutenberg(load_file)

    assert save_file.count('<a href="#section-') == len(headings)
    assert save_file.count('id="section-') == len(headings)
    for heading in headings:
        assert f">{heading}</a>" in save_file


def test_toc_generated_id_avoids_existing_paragraph_target() -> None:
    load_file = "[wpconv-toc]\n\n本文 {#section-1}\n\n## 見出し"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert '<a href="#section-2">見出し</a>' in save_file
    assert 'id="section-1"' in save_file
    assert 'id="section-2"' in save_file


def test_inline_code_does_not_turn_link_or_target_examples_into_links() -> None:
    save_file = convert_markdown_to_gutenberg("`[例](#a)` と `[語]{#a}`")

    assert "<code>[例](#a)</code>" in save_file
    assert "<code>[語]{#a}</code>" in save_file
    assert "<!-- wp:html -->" not in save_file
    assert 'id="a"' not in save_file


def test_page_jump_links_to_heading_and_paragraph() -> None:
    load_file = (
        "[見出しへ](#案内)と[本文へ](#details)\n\n"
        "## 案内 {#案内}\n\n"
        "説明文 {#details}\n\n"
        "次の段落"
    )

    save_file = convert_markdown_to_gutenberg(load_file)

    assert '<a href="#案内">見出しへ</a>' in save_file
    assert '<a href="#details">本文へ</a>' in save_file
    assert '<!-- wp:heading {"level":2,"anchor":"案内"} -->' in save_file
    assert '<h2 class="wp-block-heading" id="案内">案内</h2>' in save_file
    assert '<!-- wp:paragraph {"anchor":"details"} -->' in save_file
    assert '<p id="details">説明文</p>' in save_file
    assert save_file.count("<!-- wp:paragraph") == 3
    assert "{#details}" not in save_file


def test_markdown_link_accepts_relative_path_and_rejects_script_url() -> None:
    save_file = convert_markdown_to_gutenberg(
        "[別の記事](../guide.html#details) [危険](javascript:alert)"
    )

    assert '<a href="../guide.html#details">別の記事</a>' in save_file
    assert '<a href="javascript:' not in save_file
    assert "[危険](javascript:alert)" in save_file


def test_invalid_anchor_suffix_stays_visible() -> None:
    save_file = convert_markdown_to_gutenberg("## 見出し {#123}")

    assert "見出し {#123}" in save_file
    assert 'id="123"' not in save_file


def test_plus_marked_items_are_a_list() -> None:
    save_file = convert_markdown_to_gutenberg("+ りんご\n+ みかん")

    assert "<!-- wp:html -->" in save_file
    assert "<li>りんご</li>" in save_file
    assert "<li>みかん</li>" in save_file


def test_escaped_pipe_stays_inside_one_table_cell() -> None:
    save_file = convert_markdown_to_gutenberg("| 名前 | 説明 |\n|---|---|\n| A\\|B | 一組 |")

    assert ">A|B</td>\n          <td" in save_file
    assert save_file.count("</td>") == 2


def test_convert_markdown_converts_h2_to_heading_block() -> None:
    """##をparagraphではなくh2見出しへ変換するテストです。"""
    load_file = "## CSSについて\n\n単独です。"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert '<!-- wp:heading {"level":2} -->' in save_file
    assert '<h2 class="wp-block-heading">CSSについて</h2>' in save_file
    assert "<p>## CSSについて" not in save_file
    assert "# CSSについて" not in save_file


def test_convert_markdown_converts_h3_to_heading_block() -> None:
    """###をh3見出しへ変換するテストです。"""
    load_file = "### 見出し\n\n本文です。"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert '<!-- wp:heading {"level":3} -->' in save_file
    assert '<h3 class="wp-block-heading">見出し</h3>' in save_file
    assert "<p>### 見出し" not in save_file


def test_convert_markdown_keeps_h1_as_heading() -> None:
    """#は今まで通り見出しとして変換するテストです。"""
    load_file = "# 記事タイトル\n\n本文です。"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert '<!-- wp:heading {"level":1} -->' in save_file
    assert '<h1 class="wp-block-heading">記事タイトル</h1>' in save_file


def test_convert_markdown_separates_table_list_and_code_from_paragraph() -> None:
    """table/list/codeをparagraphの外に分離するテストです。"""
    load_file = (
        "前の文章です。\n"
        "| 名前 | 値 |\n"
        "|---|---|\n"
        "| A | 1 |\n"
        "- 項目1\n"
        "- 項目2\n"
        "```python\n"
        "print('hello')\n"
        "```\n"
        "後の文章です。"
    )

    save_file = convert_markdown_to_gutenberg(load_file)

    assert "<p>前の文章です。</p>" in save_file
    assert "<!-- wp:html -->" in save_file
    assert 'border-collapse:collapse' in save_file
    assert "<!-- wp:html -->" in save_file
    assert "<!-- wp:list-item -->" not in save_file
    assert '<div style="background-color:#f2f2f2;' in save_file
    assert "<p>後の文章です。</p>" in save_file
    assert "<p>前の文章です。<br><br>| 名前 | 値 |" not in save_file
    assert "<p>- 項目1" not in save_file
    assert "<p>```python" not in save_file


def test_convert_markdown_table_keeps_escaped_html_as_text() -> None:
    """MarkdownでエスケープされたHTML風文字列を実タグにしないテストです。"""
    load_file = (
        "| 表示例 |\n"
        "|---|\n"
        "| \\<strong>文字\\</strong> |"
    )

    save_file = convert_markdown_to_gutenberg(load_file)

    assert "<strong>文字</strong>" not in save_file
    assert "&lt;strong&gt;文字&lt;/strong&gt;" in save_file


def test_convert_markdown_adds_ordered_list_attributes() -> None:
    """番号付きリストはordered属性とwp-block-list classを付けるテストです。"""
    load_file = "1. 最初\n2. 次"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert "<!-- wp:html -->" in save_file
    assert '<ol class="wp-block-list">' in save_file
    assert "<!-- wp:list-item -->" not in save_file
    assert "<li>最初</li>" in save_file


def test_convert_markdown_wraps_unordered_list_items_with_wordpress_comments() -> None:
    """ulもWordPressのlist/list-itemコメント付きで出力するテストです。"""
    load_file = "- 項目1\n- 項目2"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert "<!-- wp:html -->" in save_file
    assert '<ul class="wp-block-list">' in save_file
    assert "<!-- wp:list-item -->" not in save_file
    assert "<li>項目1</li>" in save_file
    assert "<li>項目2</li>" in save_file
    assert "<!-- /wp:list-item -->" not in save_file
    assert "<!-- /wp:html -->" in save_file


def test_convert_markdown_merges_adjacent_unordered_list_blocks_after_render() -> None:
    """隣接したul listブロックを完全一致置換で1つに寄せるテストです。"""
    load_file = "- 項目1\n\n- 項目2"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert save_file.count("<!-- wp:html -->") == 1
    assert save_file.count("<!-- /wp:html -->") == 1
    assert save_file.count('<ul class="wp-block-list">') == 1
    assert "<li>項目1</li>" in save_file
    assert "<li>項目2</li>" in save_file
    assert (
        "</ul>\n<!-- /wp:html -->\n\n<!-- wp:html -->\n<ul class=\"wp-block-list\">"
        not in save_file
    )


def test_convert_markdown_merges_adjacent_ordered_list_blocks_after_render() -> None:
    """隣接したol listブロックも完全一致置換で1つに寄せるテストです。"""
    load_file = "1. 最初\n\n2. 次"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert save_file.count("<!-- wp:html -->") == 1
    assert save_file.count("<!-- /wp:html -->") == 1
    assert save_file.count('<ol class="wp-block-list">') == 1
    assert "<li>最初</li>" in save_file
    assert "<li>次</li>" in save_file
    assert (
        "</ol>\n<!-- /wp:html -->\n\n"
        '<!-- wp:html -->\n<ol class="wp-block-list">'
        not in save_file
    )


def test_convert_markdown_direct_media_urls_to_wordpress_blocks() -> None:
    """直URLの画像・音声・動画・ファイルをWPブロックへ変換するテストです。"""
    load_file = (
        "https://example.com/photo.jpg\n\n"
        "https://example.com/audio.mp3\n\n"
        "https://example.com/video.mp4\n\n"
        "https://example.com/manual.pdf"
    )

    save_file = convert_markdown_to_gutenberg(load_file)

    assert "<!-- wp:image" in save_file
    assert '<img src="https://example.com/photo.jpg" alt=""/>' in save_file
    assert '<!-- wp:audio {"src":"https://example.com/audio.mp3"} -->' in save_file
    assert '<audio controls src="https://example.com/audio.mp3"></audio>' in save_file
    assert '<!-- wp:video {"src":"https://example.com/video.mp4"} -->' in save_file
    assert '<video controls src="https://example.com/video.mp4"></video>' in save_file
    assert '<!-- wp:file {"href":"https://example.com/manual.pdf"} -->' in save_file
    assert '<a href="https://example.com/manual.pdf">manual.pdf</a>' in save_file


def test_convert_markdown_merges_adjacent_paragraph_blocks_after_render() -> None:
    """隣接paragraphを指定の完全一致置換で1つに整えるテストです。"""
    load_file = "1つ目の段落です。\n\n2つ目の段落です。"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert save_file.count("<!-- wp:paragraph -->") == 1
    assert save_file.count("<!-- /wp:paragraph -->") == 1
    assert "<p>1つ目の段落です。<br><br>\n2つ目の段落です。</p>" in save_file
    assert "<!-- /wp:paragraph -->\n\n<!-- wp:paragraph -->" not in save_file
    assert "</p>\n<p>" not in save_file


def test_convert_markdown_keeps_non_table_line_before_heading() -> None:
    """表ではない|行を直後の見出しより前のparagraphにするテストです。"""
    load_file = "| 普通の文章 |\n## 見出し"

    save_file = convert_markdown_to_gutenberg(load_file)

    paragraph_position = save_file.index("<p>| 普通の文章 |</p>")
    heading_position = save_file.index('<h2 class="wp-block-heading">見出し</h2>')
    assert paragraph_position < heading_position
    assert "<!-- wp:table -->" not in save_file


def test_convert_markdown_converts_inline_code() -> None:
    """単一バッククォートをinline codeへ変換するテストです。"""
    load_file = "`font-size` を使います。"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert "<code>font-size</code> を使います。" in save_file
    assert "`font-size`" not in save_file


def test_convert_markdown_converts_single_code_line_to_code_block() -> None:
    """1行だけのバッククォートコードはwp:codeへ変換するテストです。"""
    load_file = "`font-size`"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert "<!-- wp:code -->" in save_file
    assert '<pre class="wp-block-code"><code>font-size</code></pre>' in save_file
    assert "<!-- /wp:code -->" in save_file
    assert "<!-- wp:paragraph -->" not in save_file
    assert "`font-size`" not in save_file


def test_convert_markdown_does_not_parse_markdown_inside_fenced_code() -> None:
    """fenced code内の##やtable記法を見出しや表にしないテストです。"""
    load_file = (
        "```python\n"
        "## 見出しではありません\n"
        "| A | B |\n"
        "|---|---|\n"
        'print("<x>&")\n'
        "```\n"
    )

    save_file = convert_markdown_to_gutenberg(load_file)

    assert '<div style="background-color:#f2f2f2;' in save_file
    assert "<!-- wp:heading" not in save_file
    assert "<!-- wp:table -->" not in save_file
    assert "## 見出しではありません" in save_file
    assert 'print("&lt;x&gt;&amp;")' in save_file


def test_convert_markdown_fenced_python_code_keeps_body() -> None:
    """pythonフェンス内のコード本文を表示用コードとして保持するテストです。"""
    load_file = (
        "```python\n"
        "def hello():\n"
        "    print(\"Hello\")\n"
        "```\n"
    )

    save_file = convert_markdown_to_gutenberg(load_file)

    assert "<!-- wp:html -->" in save_file
    assert 'def hello():\n    print("Hello")' in save_file
    assert "&quot;" not in save_file
    assert "<!-- /wp:html -->" in save_file


def test_convert_markdown_fenced_html_code_is_escaped_for_display() -> None:
    """htmlフェンス内のタグを実行HTMLではなく表示用コードにするテストです。"""
    load_file = (
        "```html\n"
        '<h1 class="title">Hello &amp; goodbye</h1>\n'
        "```\n"
    )

    save_file = convert_markdown_to_gutenberg(load_file)

    assert '&lt;h1 class="title"&gt;Hello &amp;amp; goodbye&lt;/h1&gt;' in save_file
    assert '<h1 class="title">Hello' not in save_file
    assert "&quot;" not in save_file


def test_convert_markdown_fenced_html_code_does_not_double_escape_entities() -> None:
    """既にescape済みのHTMLコードを二重escapeしないテストです。"""
    load_file = (
        "```html\n"
        "&lt;h1&gt;Hello &amp;amp; goodbye&lt;/h1&gt;\n"
        "```\n"
    )

    save_file = convert_markdown_to_gutenberg(load_file)

    assert "&lt;h1&gt;Hello &amp;amp; goodbye&lt;/h1&gt;" in save_file
    assert "&amp;lt;h1&amp;gt;" not in save_file


def test_markdown_library_handles_setext_heading_and_nested_inline_markup() -> None:
    load_file = "見出し\n======\n\n**強調 [資料](https://example.com/)**"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert '<h1 class="wp-block-heading">見出し</h1>' in save_file
    assert '<strong>強調 <a href="https://example.com/">資料</a></strong>' in save_file


def test_markdown_line_break_keeps_wordpress_paragraph_spacing() -> None:
    save_file = convert_markdown_to_gutenberg("1行目\n2行目")

    assert "<p>1行目<br><br>\n2行目</p>" in save_file


def test_fenced_code_inside_list_keeps_line_breaks() -> None:
    load_file = "- 親\n  ```python\n  x = 1\n  y = 2\n  ```"

    save_file = convert_markdown_to_gutenberg(load_file)

    assert '<ul class="wp-block-list">' in save_file
    assert '<div style="background-color:#f2f2f2;' in save_file
    assert 'class="language-python" style=' in save_file
    assert '>x = 1\ny = 2\n</code></pre>' in save_file


def test_convert_markdown_multiline_code_keeps_line_breaks_without_leading_blank() -> None:
    """複数行コードの改行を保持し、不要な先頭空行を追加しないテストです。"""
    load_file = (
        "```json\n"
        "{\n"
        '  "name": "wp-conv",\n'
        '  "enabled": true\n'
        "}\n"
        "```\n"
    )

    save_file = convert_markdown_to_gutenberg(load_file)

    assert 'class="language-json" style=' in save_file
    assert '>{\n  "name": "wp-conv",' in save_file
    assert '\n  "enabled": true\n}' in save_file
    assert "<code>\n{" not in save_file
