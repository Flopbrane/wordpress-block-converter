"""平文をWordPress Gutenberg向けHTMLに変換するモジュールです。"""

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

import re
from typing import Any

import dictionaries.text_dict as text_rules
from blocks.paragraph import create_paragraph_block
from blocks.spacer import create_spacer_block
from dictionaries.rule_loader import get_rule as _rule
from dictionaries.rule_loader import render_template as _template


def convert_text_to_gutenberg(load_file: str) -> str:
    """平文をWordPress Gutenberg向けHTMLに変換します。"""
    normalized_load_file: str = load_file.replace("\r\n", "\n").replace("\r", "\n")
    if _looks_like_wordpress_html(normalized_load_file):
        return _clean_wordpress_html_text(normalized_load_file)

    paragraphs: list[str | Any] = [
        paragraph.strip()
        for paragraph in text_rules.TEXT_PARAGRAPH_SEPARATOR_PATTERN.split(
            normalized_load_file
        )
    ]
    blocks: list[str] = []
    clean_paragraphs: list[str | Any] = [
        paragraph for paragraph in paragraphs if paragraph.strip()
    ]

    for paragraph_index, paragraph in enumerate(clean_paragraphs):
        if paragraph_index > 0:
            blocks.append(create_spacer_block(text_rules.TEXT_PARAGRAPH_SPACER_HEIGHT))

        blocks.append(
            create_paragraph_block(
                paragraph, line_break_html=text_rules.TEXT_LINE_BREAK_HTML
            )
        )

    return "\n\n".join(blocks)


def _looks_like_wordpress_html(load_file: str) -> bool:
    """既存のWordPressブロックHTMLらしい.txtかどうかを判定します。"""
    return bool(
        _rule("converters.text_converter", "WP_BLOCK_COMMENT_PATTERN").search(load_file)
    )


def _clean_wordpress_html_text(load_file: str) -> str:
    """既存のWordPressブロックHTMLを、貼り付けやすい形に軽く整えます。"""
    lines = load_file.splitlines()
    cleaned_lines: list[str] = []

    for line_index, line in enumerate(lines):
        if _rule("converters.text_converter", "EMPTY_PARAGRAPH_LINE_PATTERN").match(
            line
        ) or _rule("converters.text_converter", "STANDALONE_BREAK_LINE_PATTERN").match(
            line
        ):
            continue

        clean_line = _fix_heading_start_line(line, lines[line_index + 1 :])
        clean_line = _fix_code_line(clean_line)
        clean_line = _fix_common_inline_tag_mistakes(clean_line)
        cleaned_lines.append(clean_line.rstrip())

    cleaned_file = "\n".join(cleaned_lines).strip()
    cleaned_file = _remove_empty_paragraph_before_blocks(cleaned_file)
    cleaned_file = _close_paragraph_before_separator(cleaned_file)
    cleaned_file = _wrap_bare_paragraph_block_text(cleaned_file)
    cleaned_file = _remove_duplicate_block_end_comments(cleaned_file)
    cleaned_file = _drop_unmatched_block_end_comments(cleaned_file)
    return f"{cleaned_file}\n"


def _fix_heading_start_line(line: str, following_lines: list[str]) -> str:
    if not _rule("converters.text_converter", "WP_HEADING_START_PATTERN").search(line):
        return line

    for following_line in following_lines:
        heading_match = _rule(
            "converters.text_converter", "WP_HEADING_TAG_PATTERN"
        ).search(following_line)
        if heading_match:
            level = heading_match.group(1)
            return _rule("converters.text_converter", "WP_HEADING_START_PATTERN").sub(
                _template(
                    "converters.text_converter", "fix_heading_start_line", level=level
                ),
                line,
            )

        if _rule("converters.text_converter", "WP_BLOCK_COMMENT_PATTERN").search(
            following_line
        ):
            break

    return line


def _fix_code_line(line: str) -> str:
    if "wp-block-separator" in line:
        return line.replace(
            _template("converters.text_converter", "fix_code_line_6"), ""
        ).replace(_template("converters.text_converter", "fix_code_line_4"), "")

    code_line_match = _rule("converters.text_converter", "CODE_LINE_PATTERN").match(
        line
    )
    if code_line_match is None:
        return line

    prefix = code_line_match.group(1)
    body = code_line_match.group(2)
    break_html = ""

    body = (
        body.replace(_template("converters.text_converter", "fix_code_line_8"), "")
        .replace(_template("converters.text_converter", "fix_code_line_7"), "")
        .replace("&gt;/code&gt;", "&gt;")
        .strip()
    )
    break_match = _rule("converters.text_converter", "TRAILING_BREAKS_PATTERN").search(
        body
    )
    if break_match:
        break_html = _normalize_break_html(break_match.group(1))
        body = body[: break_match.start()].strip()

    split_body = _split_inline_code_and_description(body)
    if split_body is not None:
        code_text, description_text = split_body
        if break_html:
            return _template(
                "converters.text_converter",
                "fix_code_line_5",
                prefix=prefix,
                code_text=code_text,
                description_text=description_text,
                break_html=break_html,
            )
        return _template(
            "converters.text_converter",
            "fix_code_line_2",
            prefix=prefix,
            code_text=code_text,
            description_text=description_text,
        )

    if break_html:
        return _template(
            "converters.text_converter",
            "fix_code_line_3",
            prefix=prefix,
            body=body,
            break_html=break_html,
        )

    return _template(
        "converters.text_converter", "fix_code_line", prefix=prefix, body=body
    )


def _normalize_break_html(break_html: str) -> str:
    break_count = len(
        re.findall(
            _rule("converters.text_converter", "normalize_break_html_pattern_1"),
            break_html,
            flags=re.IGNORECASE,
        )
    )
    if break_count >= 2:
        return _template("converters.text_converter", "normalize_break_html_2")

    return _template("converters.text_converter", "normalize_break_html")


def _split_inline_code_and_description(body: str) -> tuple[str, str] | None:
    if not body.startswith("&lt;"):
        return None

    escaped_end_index = body.find("&gt;")
    if escaped_end_index == -1:
        return None

    code_text = body[: escaped_end_index + len("&gt;")]
    description_text = body[escaped_end_index + len("&gt;") :]
    if not description_text.strip() or "&lt;" in description_text:
        return None

    return code_text, description_text


def _fix_common_inline_tag_mistakes(line: str) -> str:
    clean_line = _rule(
        "converters.text_converter", "MISORDERED_CODE_PARAGRAPH_END_PATTERN"
    ).sub(r"\1\3\2", line)
    clean_line = _rule(
        "converters.text_converter", "CODE_END_WITHOUT_LINE_START_PATTERN"
    ).sub(
        _template("converters.text_converter", "fix_common_inline_tag_mistakes"),
        clean_line,
    )
    return _rule(
        "converters.text_converter", "UNCLOSED_STRONG_BEFORE_PARAGRAPH_END_PATTERN"
    ).sub(
        _template("converters.text_converter", "fix_common_inline_tag_mistakes_2"),
        clean_line,
    )


def _remove_empty_paragraph_before_blocks(load_file: str) -> str:
    return re.sub(
        _rule(
            "converters.text_converter",
            "remove_empty_paragraph_before_blocks_pattern_1",
        ),
        "",
        load_file,
    )


def _close_paragraph_before_separator(load_file: str) -> str:
    return re.sub(
        _rule(
            "converters.text_converter", "close_paragraph_before_separator_pattern_1"
        ),
        _template("converters.text_converter", "close_paragraph_before_separator"),
        load_file,
        flags=re.IGNORECASE,
    )


def _wrap_bare_paragraph_block_text(load_file: str) -> str:
    def replace_bare_text(match: re.Match[str]) -> str:
        content = match.group(1).strip()
        if not content or re.search(
            _rule("converters.text_converter", "replace_bare_text_pattern_1"),
            content,
            re.IGNORECASE,
        ):
            return match.group(0)

        return _template(
            "converters.text_converter", "replace_bare_text", content=content
        )

    return re.sub(
        _rule("converters.text_converter", "wrap_bare_paragraph_block_text_pattern_1"),
        replace_bare_text,
        load_file,
        flags=re.DOTALL,
    )


def _remove_duplicate_block_end_comments(load_file: str) -> str:
    return re.sub(
        _rule(
            "converters.text_converter", "remove_duplicate_block_end_comments_pattern_1"
        ),
        r"\1",
        load_file,
    )


def _drop_unmatched_block_end_comments(load_file: str) -> str:
    cleaned_lines: list[str] = []
    block_stack: list[str] = []

    for line in load_file.splitlines():
        block_matches = list(
            _rule("converters.text_converter", "WP_BLOCK_COMMENT_PATTERN").finditer(
                line
            )
        )
        if not block_matches:
            cleaned_lines.append(line)
            continue

        keep_line = True
        for block_match in block_matches:
            is_end_comment = bool(block_match.group(1))
            block_name = block_match.group(2)
            if not is_end_comment:
                block_stack.append(block_name)
                continue

            if block_stack and block_stack[-1] == block_name:
                block_stack.pop()
                continue

            keep_line = not _rule(
                "converters.text_converter", "WP_BLOCK_COMMENT_PATTERN"
            ).fullmatch(line.strip())

        if keep_line:
            cleaned_lines.append(line)

    return "\n".join(cleaned_lines)


def __getattr__(name: str) -> Any:
    """JSONの変換辞書を読み込みます。"""
    return _rule("converters.text_converter", name)
