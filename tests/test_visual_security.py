import pytest

from blocks.visual_security import validate_visual_source
from converters.markdown_converter import convert_markdown_to_gutenberg


def test_default_visual_output_preserves_source_without_external_libraries():
    result = convert_markdown_to_gutenberg("```mermaid\nflowchart TD\n A-->B\n```")
    assert "A--&gt;B" in result
    assert "<script" not in result and "https://" not in result


def test_explicit_external_option_keeps_strict_and_bounded_mermaid(monkeypatch):
    monkeypatch.setattr("converters.markdown_it_converter.visual_options", lambda: {"allow_external_scripts": True})
    result = convert_markdown_to_gutenberg("```mermaid\nflowchart TD\n A-->B\n```")
    assert "securityLevel: 'strict'" in result
    assert "maxTextSize: 50000" in result and "maxEdges: 200" in result


def test_visual_source_and_document_counts_are_bounded():
    with pytest.raises(ValueError):
        validate_visual_source("x" * 50_001, "mermaid")
    with pytest.raises(ValueError):
        convert_markdown_to_gutenberg(("```mermaid\nflowchart TD\n A-->B\n```\n\n") * 21)


def test_geojson_and_stl_limits_use_small_fixtures():
    for source in ("[" * 66 + "0" + "]" * 66, '{"value":NaN}', "invalid"):
        with pytest.raises(ValueError):
            validate_visual_source(source, "geojson")
    validate_visual_source('{"type":"Point","coordinates":[0,0]}', "geojson")
