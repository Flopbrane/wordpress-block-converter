import pytest

from converters.hi_security_filter import apply_hi_security_filter
from converters.safe_output import is_safe_url, validate_safe_output
from main import convert_file, convert_text_content
from repair_mode import repair_wordpress_html


def test_urls_follow_explicit_schemes_and_relative_policy():
    for value in (
        "https://example.com/a",
        "/article/",
        "#section",
        "mailto:user@example.com",
        "tel:+8100",
    ):
        assert is_safe_url(value)
    for value in (
        "//example.com/a",
        "https://",
        "https://example.com:invalid",
        "relative.html",
        "https://example.com/ space",
        "https:\\example.com",
    ):
        assert not is_safe_url(value)
    assert not is_safe_url("mailto:user@example.com", image=True)


def test_filter_removes_invalid_urls_and_preserves_text():
    result = apply_hi_security_filter(
        '<p><a href="https://">label</a><a href="/article/">valid</a></p>'
    )
    assert 'href="https://"' not in result and "label" in result
    assert 'href="/article/"' in result


def test_final_check_preserves_source_whitespace():
    source = "<!-- wp:paragraph -->\n<p>一行<br><br>\n  次行<code>  x\n\ty</code></p>\n<!-- /wp:paragraph -->"
    assert validate_safe_output(source) == source


def test_after_rewrite_output_is_checked_in_text_and_file_routes(tmp_path, monkeypatch):
    source = tmp_path / "sample.md"
    target = tmp_path / "sample.wp_html"
    source.write_text("sample")
    target.write_text("keep")
    # 未許可の任意要素を模擬し、辞書由来の書式調整後も検査する。
    monkeypatch.setattr(
        "main.apply_rewrite_style", lambda *args, **kwargs: "<iframe></iframe>"
    )
    for mode in ("middle", "office", "high-security", "hi-security"):
        with pytest.raises(ValueError):
            convert_text_content("sample", "sample.md", mode)
        with pytest.raises(ValueError):
            convert_file(source, target, mode)
    assert target.read_text() == "keep"


def test_repair_route_checks_final_rewrite(monkeypatch):
    monkeypatch.setattr(
        "repair_mode.apply_rewrite_style", lambda *args, **kwargs: "<iframe></iframe>"
    )
    with pytest.raises(ValueError):
        repair_wordpress_html("<p>sample</p>", "middle")


def test_bad_final_attributes_and_comments_are_refused():
    for source in (
        '<p style="color:red">sample</p>',
        '<!-- wp:paragraph {"unknown":true} -->',
        "<!-- custom comment -->",
    ):
        with pytest.raises(ValueError):
            validate_safe_output(source)


def test_editable_mode_list_cannot_disable_final_validation(monkeypatch):
    import dictionaries.hi_security_dict as rules

    monkeypatch.setattr(rules, "SAFE_CONVERSION_MODES", ())
    monkeypatch.setattr(
        "main.apply_rewrite_style", lambda *args, **kwargs: "<iframe></iframe>"
    )
    with pytest.raises(ValueError):
        convert_text_content("sample", "sample.md", "high-security")
