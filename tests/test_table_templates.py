"""テーブル出力テンプレートと標準保存形のテストです。"""

from __future__ import annotations

import json
from pathlib import Path

from blocks.table import create_table_block_from_rows
from dictionaries import table_templates
from lint import lint_wp_html


def test_standard_table_uses_custom_html_and_keeps_table_shape() -> None:
    """生成表は本文幅内で折り返すカスタムHTMLとセル装飾を持ちます。"""
    save_file = create_table_block_from_rows(["項目"], [["内容"]])

    assert save_file.startswith(
        '<!-- wp:html -->\n<div class="wp-converter-table-scroll"'
    )
    assert "overflow-x:auto" not in save_file
    assert (
        'style="display:inline-block;width:fit-content;max-width:100%;overflow-x:hidden;box-sizing:border-box;'
        in save_file
    )
    assert (
        '<figure class="wp-block-table" style="margin:0;width:auto;max-width:100%;">'
        in save_file
    )
    assert (
        '<table style="display:table;border-collapse:collapse;width:max-content;max-width:100%;min-width:0;table-layout:fixed;'
        in save_file
    )
    assert "white-space:normal;overflow-wrap:anywhere;word-break:normal;" in save_file
    assert '<thead>\n        <tr>\n          <th style="background-color:#eef8ff;' in save_file
    assert '<tbody>\n        <tr>\n          <td style="background-color:#ffffff;' in save_file
    assert (
        'border:1px solid #cccccc;padding:5px 10px;font-weight:bold;vertical-align:middle;white-space:normal;overflow-wrap:anywhere;text-align:center;">項目</th>'
        in save_file
    )
    assert (
        'padding:5px 10px;vertical-align:middle;white-space:normal;overflow-wrap:anywhere;text-align:left;">内容</td>'
        in save_file
    )
    assert save_file.endswith("</table>\n  </figure>\n</div>\n<!-- /wp:html -->")
    assert "has-fixed-layout" not in save_file
    assert "min-width:100%" not in save_file
    assert "<strong>" not in save_file
    assert lint_wp_html(save_file) == []


def test_explicit_column_alignment_overrides_header_default() -> None:
    """Markdownなどの列揃え指定は見出し中央の既定値より優先します。"""
    save_file = create_table_block_from_rows(
        ["左", "中央", "右"],
        [["A", "B", "C"]],
        alignments=["left", "center", "right"],
    )

    assert 'text-align:left;">左</th>' in save_file
    assert 'text-align:center;">中央</th>' in save_file
    assert 'text-align:right;">右</th>' in save_file
    assert 'text-align:left;">A</td>' in save_file
    assert 'text-align:center;">B</td>' in save_file
    assert 'text-align:right;">C</td>' in save_file


def test_header_only_table_does_not_emit_empty_tbody() -> None:
    """コアsaveが作らない空tbodyを出力しないテストです。"""
    save_file = create_table_block_from_rows(["項目"], [])

    assert "<thead>" in save_file
    assert "<tbody>" not in save_file


def test_table_template_json_has_required_output_sections() -> None:
    """UTF-8辞書が通常実行で読み込め、必要項目を持つテストです。"""
    load_file = table_templates.load_table_templates()

    assert "wordpress_core_version" not in load_file
    assert "overflow-x:hidden" in load_file["standard_table"]["container_open"]
    assert "border-collapse:collapse" in load_file["standard_table"]["table_open"]
    assert "background-color:" in load_file["standard_table"]["cell_style"]["td"]
    assert load_file["custom_html"]["block_open"] == "<!-- wp:html -->"


def test_table_output_uses_editable_json_template(
    tmp_path: Path,
    monkeypatch,
) -> None:
    """外形変更がPython修正ではなくJSON差し替えで反映されるテストです。"""
    load_file = json.loads(
        table_templates.TABLE_TEMPLATE_PATH.read_text(encoding="utf-8")
    )
    load_file["standard_table"]["generated_figure_open"] = (
        '<figure class="wp-block-table test-template">'
    )
    load_file["standard_table"]["cell_style"]["td"] = "background-color:#fedcba;"
    load_file_path = tmp_path / "table_block_templates.json"
    load_file_path.write_text(
        json.dumps(load_file, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    monkeypatch.setattr(table_templates, "TABLE_TEMPLATE_PATH", load_file_path)
    save_file = create_table_block_from_rows(["項目"], [["内容"]])

    assert '<figure class="wp-block-table test-template">' in save_file
    assert "background-color:#fedcba;text-align:left;" in save_file


def test_pyinstaller_spec_packages_table_template_dictionary() -> None:
    """配布版にもテーブル辞書を同梱する設定を確認するテストです。"""
    spec_text = Path("wp-converter.spec").read_text(encoding="utf-8")

    assert "dictionary_data" in spec_text and "glob('*.json')" in spec_text
