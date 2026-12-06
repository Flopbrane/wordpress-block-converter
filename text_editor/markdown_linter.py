"""text_editor向けの小さなMarkdown文法チェックです。"""
from __future__ import annotations

import re

from converters.markdown_role_markers import RoleMarkerError, expand_role_markers
from text_editor.linter import LintIssue

CODE_FENCE_PATTERN = re.compile(r"^\s*(`{3,}|~{3,})")
HEADING_WITHOUT_SPACE_PATTERN = re.compile(r"^\s{0,3}#{1,6}[^#\s]")
LINK_START_PATTERN = re.compile(r"!?\[[^\]]*\]\(")
UNESCAPED_BACKTICK_PATTERN = re.compile(r"(?<!\\)`")
REFERENCE_DEFINITION_PATTERN = re.compile(r"^\s{0,3}\[([^\]\n]+)\]:\s*\S+")
REFERENCE_LINK_PATTERN = re.compile(r"(?<!!)\[([^\]\n]+)\]\[([^\]\n]*)\]")
INLINE_CODE_SEGMENT_PATTERN = re.compile(r"(`+[^`\n]*`+)")


def lint_markdown(load_file: str) -> list[LintIssue]:
    """構造を壊しやすいMarkdown記法だけを確認します。"""
    issues: list[LintIssue] = []
    reference_keys = _collect_reference_keys(load_file)
    open_fence: str | None = None
    code_fence_start_line = 0

    for line_number, line in enumerate(load_file.splitlines(), start=1):
        fence_match = CODE_FENCE_PATTERN.match(line)
        if open_fence is not None:
            if fence_match and fence_match.group(1)[0] == open_fence[0] and len(fence_match.group(1)) >= len(open_fence):
                suffix = line[fence_match.end():].strip()
                if not suffix:
                    open_fence = None
                elif re.fullmatch(r"[;,.]+", suffix):
                    issues.append(LintIssue(
                        "warning",
                        line_number,
                        "コードフェンスの閉じ記号の後ろに句読記号があります。コードが次の本文まで続く可能性があります。",
                        "閉じ行は ``` のみとし、SQLの ; は直前のコード行末へ移してください。",
                    ))
            continue
        if fence_match:
            open_fence = fence_match.group(1)
            code_fence_start_line = line_number
            continue

        if REFERENCE_DEFINITION_PATTERN.match(line):
            continue

        segments = INLINE_CODE_SEGMENT_PATTERN.split(line)
        for segment in segments[::2]:
            for reference in REFERENCE_LINK_PATTERN.finditer(segment):
                key = " ".join((reference.group(2) or reference.group(1)).split()).casefold()
                if key not in reference_keys:
                    issues.append(LintIssue(
                        "warning",
                        line_number,
                        f"参照リンク [{key}] の定義がありません。",
                        f"[{key}]: https://example.com/ の行を追加してください。",
                    ))

        if HEADING_WITHOUT_SPACE_PATTERN.match(line):
            issues.append(
                LintIssue(
                    "warning",
                    line_number,
                    "Markdown見出しの#直後に半角スペースがありません。",
                    "# 見出し、## 見出しのように半角スペースを入れてください。",
                )
            )

        for link_match in LINK_START_PATTERN.finditer(line):
            if ")" not in line[link_match.end():]:
                issues.append(
                    LintIssue(
                        "error",
                        line_number,
                        "Markdownリンクまたは画像の閉じ丸括弧がありません。",
                        "[表示名](URL) または ![代替テキスト](URL) の形にしてください。",
                    )
                )
                break

        inline_backticks = UNESCAPED_BACKTICK_PATTERN.findall(line)
        if len(inline_backticks) % 2:
            issues.append(
                LintIssue(
                    "warning",
                    line_number,
                    "インラインコードのバッククォートが対になっていません。",
                    "`code` のように、同じ行で前後を囲んでください。",
                )
            )

    if open_fence is not None:
        issues.append(
            LintIssue(
                "error",
                code_fence_start_line,
                "Markdownコードブロックが閉じられていません。",
                "コードの最後に ``` を追加してください。",
            )
        )
    try:
        expand_role_markers(load_file)
    except RoleMarkerError as error:
        issues = [
            issue for issue in issues
            if not (
                issue.line == error.line_number
                and issue.message == "Markdownコードブロックが閉じられていません。"
            )
        ]
        issues.append(LintIssue("error", error.line_number, str(error), error.suggestion or "@@@ の開始・終了行を確認してください。"))
    return issues


def _collect_reference_keys(load_file: str) -> set[str]:
    """コード内を除いた参照リンク定義の名前を集めます。"""
    keys: set[str] = set()
    open_fence: str | None = None
    for line in load_file.splitlines():
        fence_match = CODE_FENCE_PATTERN.match(line)
        if open_fence is not None:
            if (
                fence_match
                and fence_match.group(1)[0] == open_fence[0]
                and len(fence_match.group(1)) >= len(open_fence)
                and not line[fence_match.end():].strip()
            ):
                open_fence = None
            continue
        if fence_match:
            open_fence = fence_match.group(1)
            continue
        definition = REFERENCE_DEFINITION_PATTERN.match(line)
        if definition:
            keys.add(" ".join(definition.group(1).split()).casefold())
    return keys
