"""JSONを編集した直後の変換と、壊れた辞書の扱いを確認します。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from blocks.paragraph import create_paragraph_block
from blocks.table import create_table_block_from_rows
from converters.markdown_converter import convert_markdown_to_gutenberg
from converters.text_converter import convert_text_to_gutenberg
from converters.wp_txt_converter import convert_wp_txt_to_gutenberg
from dictionaries import rule_loader, table_templates


@pytest.fixture
def editable_dictionaries(tmp_path: Path, monkeypatch) -> Path:
    for name in (
        rule_loader.STANDARD_RULES,
        rule_loader.REPLACE_BLOCKS,
        rule_loader.REPLACE_TABLES,
        rule_loader.STANDARD_MARKERS,
    ):
        source = rule_loader.dictionary_path(name)
        destination = tmp_path / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(source.read_bytes())
    monkeypatch.setattr(rule_loader, "dictionary_path", lambda name: tmp_path / name)
    monkeypatch.setattr(
        table_templates, "TABLE_TEMPLATE_PATH", tmp_path / rule_loader.REPLACE_TABLES
    )
    return tmp_path


def _edit(directory: Path, name: str, section: str, key: str, value) -> None:
    save_file_path = directory / name
    save_data = json.loads(save_file_path.read_text(encoding="utf-8"))
    save_data[section][key] = value
    save_file_path.write_text(
        json.dumps(save_data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def test_callout_color_and_padding_reload_without_restart(
    editable_dictionaries: Path,
) -> None:
    source = "@@@INFO\na\nb\n@@@END"
    assert "#E8F4FC" in convert_markdown_to_gutenberg(source)
    _edit(
        editable_dictionaries,
        rule_loader.STANDARD_RULES,
        "converters.markdown_role_markers",
        "ROLE_STYLES",
        {"INFO": {"$type": "tuple", "items": ["#123456", "#abcdef", ""]}},
    )
    _edit(
        editable_dictionaries,
        rule_loader.REPLACE_BLOCKS,
        "converters.markdown_role_markers",
        "render_role_style",
        "color:{color};background-color:{background};padding:7px;",
    )
    save_data = convert_markdown_to_gutenberg(source)
    assert "color:#123456;background-color:#abcdef;padding:7px;" in save_data
    assert "a<br>\nb" in save_data and "<p>" not in save_data


def test_standard_markdown_emphasis_uses_json(editable_dictionaries: Path) -> None:
    assert "<strong>important</strong>" in convert_markdown_to_gutenberg(
        "**important**"
    )
    _edit(
        editable_dictionaries,
        rule_loader.REPLACE_BLOCKS,
        "markdown_tokens",
        "strong_open",
        '<strong class="custom-emphasis"{attributes}>',
    )
    assert (
        '<strong class="custom-emphasis">important</strong>'
        in convert_markdown_to_gutenberg("**important**")
    )


def test_json_renderer_preserves_inline_code_escaping() -> None:
    save_data = convert_markdown_to_gutenberg('Example `"<tag> &"` here')
    assert "<code>&quot;&lt;tag&gt; &amp;&quot;</code>" in save_data


def test_spacer_pattern_change_reaches_markdown_converter(
    editable_dictionaries: Path,
) -> None:
    _edit(
        editable_dictionaries,
        rule_loader.STANDARD_RULES,
        "dictionaries.markdown_dict",
        "MARKDOWN_SPACER_PATTERN",
        {"$type": "regex", "pattern": r"^gap:(\d+)$", "flags": []},
    )
    save_data = convert_markdown_to_gutenberg("before\ngap:63\nafter")
    assert '<!-- wp:spacer {"height":"63px"} -->' in save_data
    assert "<p>before</p>" in save_data and "<p>after</p>" in save_data


def test_wp_txt_marker_changes_rebuild_tag_pairs(editable_dictionaries: Path) -> None:
    _edit(
        editable_dictionaries,
        rule_loader.STANDARD_RULES,
        "dictionaries.wp_txt_dict",
        "WP_TXT_CODE_START_EN",
        "[ExampleCode]",
    )
    _edit(
        editable_dictionaries,
        rule_loader.STANDARD_RULES,
        "dictionaries.wp_txt_dict",
        "WP_TXT_CODE_END_EN",
        "[/ExampleCode]",
    )
    save_data = convert_wp_txt_to_gutenberg(
        "[ExampleCode]\n  keep <tag>\n[/ExampleCode]"
    )
    assert "<!-- wp:code -->" in save_data
    assert "  keep &lt;tag&gt;" in save_data
    assert "ExampleCode" not in save_data


def test_default_paragraph_break_reloads(editable_dictionaries: Path) -> None:
    assert "a<br>\nb" in create_paragraph_block("a\nb")
    _edit(
        editable_dictionaries,
        rule_loader.REPLACE_BLOCKS,
        "blocks.paragraph",
        "create_paragraph_block",
        "<br><br>",
    )
    assert "a<br><br>\nb" in create_paragraph_block("a\nb")


def test_plain_text_break_reloads(editable_dictionaries: Path) -> None:
    assert "a<br><br>\nb" in convert_text_to_gutenberg("a\nb")
    _edit(
        editable_dictionaries,
        rule_loader.REPLACE_BLOCKS,
        "dictionaries.text_dict",
        "TEXT_LINE_BREAK_HTML",
        "<br>",
    )
    assert "a<br>\nb" in convert_text_to_gutenberg("a\nb")


def test_table_style_reloads_without_cache_clear(editable_dictionaries: Path) -> None:
    assert "#abcdef" not in create_table_block_from_rows(["head"], [["cell"]])
    save_file_path = editable_dictionaries / rule_loader.REPLACE_TABLES
    save_data = json.loads(save_file_path.read_text(encoding="utf-8"))
    save_data["standard_table"]["cell_style"]["td"] = "background-color:#abcdef;"
    save_file_path.write_text(json.dumps(save_data), encoding="utf-8")
    assert "background-color:#abcdef" in create_table_block_from_rows(
        ["head"], [["cell"]]
    )


@pytest.mark.parametrize("content", ['{"broken":', '{"same":1,"same":2}'])
def test_invalid_json_reports_dictionary_and_reason(
    editable_dictionaries: Path, content: str
) -> None:
    (editable_dictionaries / rule_loader.STANDARD_RULES).write_text(
        content, encoding="utf-8"
    )
    with pytest.raises(ValueError, match="standard_rules.json"):
        convert_markdown_to_gutenberg("@@@INFO\nbody\n@@@END")


def test_circular_rule_reference_is_reported(editable_dictionaries: Path) -> None:
    _edit(
        editable_dictionaries,
        rule_loader.STANDARD_RULES,
        "dictionaries.text_dict",
        "TEXT_LINE_BREAK_HTML",
        {"$ref": "dictionaries.text_dict.TEXT_LINE_BREAK_HTML"},
    )
    with pytest.raises(ValueError, match="循環"):
        convert_text_to_gutenberg("body")


def test_broken_regex_is_reported_with_key(editable_dictionaries: Path) -> None:
    _edit(
        editable_dictionaries,
        rule_loader.STANDARD_RULES,
        "converters.markdown_role_markers",
        "FENCE_PATTERN",
        {"$type": "regex", "pattern": "[", "flags": []},
    )
    with pytest.raises(ValueError, match="FENCE_PATTERN"):
        convert_markdown_to_gutenberg("body")


def test_unknown_template_field_is_reported(editable_dictionaries: Path) -> None:
    _edit(
        editable_dictionaries,
        rule_loader.REPLACE_BLOCKS,
        "blocks.paragraph",
        "create_paragraph_block_2",
        "<p>{missing}</p>",
    )
    with pytest.raises(ValueError, match="missing"):
        create_paragraph_block("body")


def test_external_dictionary_directory_is_preferred(
    tmp_path: Path, monkeypatch
) -> None:
    import sys

    external = tmp_path / "dictionaries"
    external.mkdir()
    (external / "conversion_rules.json").write_text(
        '{"test":{"key":"external"}}', encoding="utf-8-sig"
    )
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "wp-converter.exe"))
    assert rule_loader.get_rule("test", "key") == "external"
    with pytest.raises(ValueError, match="replace_blocks.json"):
        rule_loader.load_json(rule_loader.REPLACE_BLOCKS)


def test_all_shipped_rules_can_be_resolved() -> None:
    for section, entries in rule_loader.load_json(rule_loader.STANDARD_RULES).items():
        for name in entries:
            rule_loader.get_rule(section, name)
