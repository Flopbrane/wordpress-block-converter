"""生成ソースの可読性、保護領域、架空の大規模表の回帰テスト。"""

import json
import re
from html.parser import HTMLParser
from time import perf_counter

import pytest

from blocks.layout import create_cta_block, create_media_text_block
from blocks.media import create_audio_block, create_file_block, create_video_block
from blocks.paragraph import create_paragraph_block
from blocks.readable_html import (
    format_generated_breaks,
    format_generated_css,
    formatting_options,
)
from blocks.table import create_table_block, create_table_block_from_rows
from converters.markdown_converter import convert_markdown_to_gutenberg
from dictionaries import rule_loader
from main import convert_text_content


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_break_runs_preserve_existing_whitespace_and_are_idempotent(newline):
    source = f"a<br>b<br><br>c<br><br><br>d<br>{newline} e"
    expected = f"a<br>\nb<br><br>\nc<br><br><br>\nd<br>{newline} e"
    assert format_generated_breaks(source) == expected
    assert format_generated_breaks(expected) == expected
    assert create_paragraph_block(f"a{newline}b").count("<br>\n") == 1


@pytest.mark.parametrize(
    "tag", ["pre", "code", "script", "style", "textarea", "svg", "math"]
)
def test_protected_content_and_attributes_are_byte_preserved(tag):
    source = f'<{tag} data-value="<br>">\n\t  a<br><br>b\n\n</{tag}>'
    assert format_generated_breaks(source + "<br>x") == source + "<br>\nx"


def test_whitespace_sensitive_region_and_inline_boundaries_are_preserved():
    source = '<span style="white-space:pre-wrap">a<br>  b\n\t</span>'
    source += '<a href="https://example.com/a;b" title="<br>">a</a><strong>b</strong>'
    assert format_generated_breaks(source) == source


@pytest.mark.parametrize("mode", ["normal", "middle", "high-security", "office"])
def test_generated_source_newlines_do_not_change_break_count(mode):
    result = convert_text_content(
        "First line\n  Second line\n\nThird paragraph", "sample.txt", mode
    )
    assert result.count("<br>") == 2
    assert "<br><br>\n  " in result


def test_closing_tags_in_generated_layouts_and_media_start_new_lines():
    media = create_media_text_block("https://example.com/image.png", text="Body")
    assert "</figure>\n<div" in media
    assert "</div>\n</div>\n<!-- /wp:media-text -->" in media
    button = create_cta_block("Title", "Body", "Open", "https://example.com")
    assert "</a>\n</div>\n<!-- /wp:button -->\n</div>" in button
    assert "</video>\n</figure>" in create_video_block("https://example.com/a.mp4")
    assert "</audio>\n</figure>" in create_audio_block("https://example.com/a.mp3")
    assert "</a>\n</div>" in create_file_block("https://example.com/a.pdf")


def test_readability_settings_are_editable_and_legacy_dictionary_is_supported(
    tmp_path, monkeypatch
):
    data = rule_loader.load_json(rule_loader.REPLACE_BLOCKS).copy()
    load_file_path = tmp_path / "replace_blocks.json"
    original_load_json = rule_loader.load_json
    monkeypatch.setattr(
        "blocks.readable_html.load_json",
        lambda _: rule_loader.load_json_path(load_file_path),
    )
    data["html_readability"] = {"indent": "\t", "css_line_length": 12}
    load_file_path.write_text(json.dumps(data), encoding="utf-8")
    result = create_table_block_from_rows(["A"], [["B"]])
    assert "\n\t\t\t\t<tr>\n\t\t\t\t\t<td" in result
    assert "background-color:#ffffff;\n" in result
    data.pop("html_readability")
    load_file_path.write_text(json.dumps(data), encoding="utf-8")
    assert (
        formatting_options()
        == original_load_json(rule_loader.REPLACE_BLOCKS)["html_readability"]
    )
    data["html_readability"] = {"indent": "bad", "css_line_length": 12}
    load_file_path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="html_readability"):
        formatting_options()


def test_existing_macro_break_rule_would_add_another_source_newline():
    # wp_html_replace.json の現行ルールを再現。既に整形済みなので実行は不要です。
    result = convert_markdown_to_gutenberg("a\nb\n\n@@@\n\nc")
    assert "<br><br>\n" in result
    assert "<!-- wp:spacer " in result
    assert "@@@" not in result
    replaced = re.sub("<br><br>", "<br><br>\n", result)
    assert "<br><br>\n\n" in replaced
    assert replaced.count("<br>") == result.count("<br>")


def test_long_css_only_breaks_at_safe_declarations():
    css = (
        "padding:1px;" * 35
        + 'content:"a;b:c";background:url(data:image/png;base64,ABC);width:calc(1px + var(--x));'
    )
    # カスタムプロパティを含むCSSは保守的にそのまま残します。
    assert format_generated_css(css) == css
    css = (
        "padding:1px;" * 35
        + 'content:"a;b:c";background:url(data:image/png;base64,ABC);width:calc(1px + 2px);'
    )
    result = format_generated_css(css, "    ")
    assert 'content:"a;b:c";\n' in result
    assert "url(data:image/png;base64,ABC)" in result
    assert result.replace("\n    ", "") == css
    assert format_generated_css(result, "    ") == result
    assert (
        format_generated_css(css + 'content:"unfinished') == css + 'content:"unfinished'
    )
    assert format_generated_css(css + "--value:{a;b};") == css + "--value:{a;b};"


def test_generated_table_preserves_inline_code_empty_cells_and_alignment():
    source = create_table_block_from_rows(
        ["Head", "Other"],
        [["<code>  a\n\tb\n\n</code>", ""]],
        alignments=["right", "left"],
        preserve_html=True,
    )
    assert "\n      <tbody>\n        <tr>\n          <td" in source
    assert "<code>  a\n\tb\n\n</code>" in source
    assert "text-align:right;" in source
    assert source.count("<td") == 2
    assert source.count("<!-- wp:html -->") == 1


def test_imported_table_and_wordpress_code_are_preserved():
    source = '<table style="white-space:pre"><tr><td data-x="a;b">  x<br> y</td></tr></table>'
    assert source in create_table_block(source)
    code = '<!-- wp:code -->\n<pre class="wp-block-code"><code>  a\n\tb\n\n</code></pre>\n<!-- /wp:code -->'
    assert convert_text_content(code, "sample.wp_html", "normal") == code


def test_callout_code_indentation_and_spacer_boundaries():
    source = "@@@INFO\na\nb\n  indented\n  next\n```text\n  a\n\tb\n\n@@@END\n```\n@@@END\n\n@@@\n\nafter"
    result = convert_markdown_to_gutenberg(source)
    assert "a<br>\nb" in result
    assert 'white-space:pre-wrap;">indented<br>next</span>' in result
    assert "  a\n\tb\n\n@@@END" in result
    assert "<!-- wp:spacer " in result
    assert "@@@<br>" not in result
    assert result.count("<!-- wp:html -->") == result.count("<!-- /wp:html -->")


class _Cells(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = 0
        self.cells = []
        self.active = False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.rows += 1
        if tag in {"th", "td"}:
            self.active = True
            self.cells.append("")

    def handle_endtag(self, tag):
        if tag in {"th", "td"}:
            self.active = False

    def handle_data(self, data):
        if self.active:
            self.cells[-1] += data


@pytest.mark.parametrize("extension", ["md", "csv", "tsv", "json"])
def test_large_synthetic_table_preserves_every_cell(extension):
    headers = [f"column-{column}" for column in range(6)]
    rows = [[f"row-{row}-col-{column}" for column in range(6)] for row in range(1436)]
    if extension == "md":
        source = "\n".join(
            "| " + " | ".join(row) + " |" for row in [headers, ["---"] * 6, *rows]
        )
    elif extension == "json":
        source = json.dumps([dict(zip(headers, row, strict=True)) for row in rows])
    else:
        separator = "," if extension == "csv" else "\t"
        source = "\n".join(separator.join(row) for row in [headers, *rows])
    start = perf_counter()
    result = convert_text_content(source, f"sample.{extension}", "normal")
    elapsed = perf_counter() - start
    parsed = _Cells()
    parsed.feed(result)
    assert parsed.rows == 1437
    assert parsed.cells == headers + [cell for row in rows for cell in row]
    assert max(map(len, result.splitlines())) < 512
    assert len(re.findall(r"^        <tr>", result, re.MULTILINE)) == 1437
    print(
        json.dumps(
            {
                "format": extension,
                "characters": len(result),
                "bytes": len(result.encode("utf-8")),
                "lines": len(result.splitlines()),
                "max_line": max(map(len, result.splitlines())),
                "seconds": round(elapsed, 3),
            }
        )
    )
