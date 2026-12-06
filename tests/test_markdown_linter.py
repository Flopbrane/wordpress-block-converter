"""Markdown編集用lintの回帰テストです。"""
from __future__ import annotations

from text_editor.markdown_linter import lint_markdown


def test_markdown_lint_accepts_standard_editor_template() -> None:
    load_file = (
        "## 見出し\n\n"
        "- 項目\n\n"
        "[公式](https://example.com/)\n\n"
        "```\nprint('ok')\n```"
    )

    assert lint_markdown(load_file) == []


def test_markdown_lint_reports_unclosed_code_fence() -> None:
    issues = lint_markdown("本文\n\n```\nprint('open')")

    assert len(issues) == 1
    assert issues[0].line == 3
    assert issues[0].level == "error"
    assert "コードブロック" in issues[0].message


def test_markdown_lint_warns_about_punctuation_after_closing_fence() -> None:
    issues = lint_markdown("```sql\nSELECT ID FROM wp_posts\n```;\n本文\n```")

    assert len(issues) == 1
    assert issues[0].level == "warning"
    assert issues[0].line == 3
    assert "閉じ記号" in issues[0].message
    assert "```" in issues[0].hint


def test_markdown_lint_reports_heading_without_space() -> None:
    issues = lint_markdown("##見出し")

    assert len(issues) == 1
    assert issues[0].level == "warning"
    assert "半角スペース" in issues[0].message


def test_markdown_lint_reports_unclosed_link_parenthesis() -> None:
    issues = lint_markdown("[公式](https://example.com/")

    assert len(issues) == 1
    assert issues[0].level == "error"
    assert "閉じ丸括弧" in issues[0].message


def test_markdown_lint_reports_unpaired_inline_backtick() -> None:
    issues = lint_markdown("`font-size を使います。")

    assert len(issues) == 1
    assert issues[0].level == "warning"
    assert "バッククォート" in issues[0].message


def test_markdown_lint_ignores_markdown_symbols_inside_code_fence() -> None:
    load_file = "```\n##見出し\n[リンク](broken\n`code\n```"

    assert lint_markdown(load_file) == []
def test_tilde_fence_is_checked_and_protects_inner_markdown() -> None:
    assert lint_markdown("~~~md\n##見出しではない\n~~~") == []
    issues = lint_markdown("~~~md\n本文")
    assert any(issue.level == "error" for issue in issues)


def test_missing_reference_link_is_warned() -> None:
    assert lint_markdown("[案内][ref]\n\n[ref]: https://example.com/") == []
    issues = lint_markdown("[案内][missing]")
    assert any("[missing]" in issue.message for issue in issues)
    code_only = "```md\n[ref]: https://example.com/\n```\n[案内][ref]"
    assert any("[ref]" in issue.message for issue in lint_markdown(code_only))
