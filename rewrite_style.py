"""Middle / High-Security向けの表示スタイル調整です。"""

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

import dictionaries.hi_security_dict as hi_security_rules
from dictionaries.hi_security_dict import normalize_conversion_mode
from dictionaries.rule_loader import get_rule as _rule
from dictionaries.rule_loader import load_json_path
from dictionaries.rule_loader import render_template as _template

CORRECT_DATA_FILE_NAME = "correct_data.json"


def apply_rewrite_style(
    save_file: str,
    mode: str = hi_security_rules.NORMAL_MODE,
    correct_data_path: str | Path | None = None,
    *,
    preserve_breaks: bool = False,
) -> str:
    """modeに応じて、WordPressに貼りやすい表示スタイルへ整えます。"""
    normalized_mode: str = normalize_conversion_mode(mode)
    if normalized_mode not in _rule("rewrite_style", "REWRITE_STYLE_MODES"):
        return save_file

    code_wrap_ignore_words: set[str] = load_code_wrap_ignore_words(correct_data_path)
    save_file = _normalize_heading_blocks(save_file)
    return _rule("rewrite_style", "PARAGRAPH_BLOCK_PATTERN").sub(
        lambda paragraph_match: _rewrite_paragraph_block(
            paragraph_match,
            code_wrap_ignore_words,
            preserve_breaks,
        ),
        save_file,
    )


def load_code_wrap_ignore_words(
    correct_data_path: str | Path | None = None,
) -> set[str]:
    """correct_data.jsonからcode囲み除外ワードを読み込みます。"""
    load_path: Path | None = (
        Path(correct_data_path)
        if correct_data_path is not None
        else _find_correct_data_path()
    )
    if load_path is None or not load_path.exists():
        return _rule("rewrite_style", "DEFAULT_CODE_WRAP_IGNORE_WORDS").copy()

    correct_data = load_json_path(load_path)
    words = correct_data.get("code_wrap_ignore_words")
    if not isinstance(words, list) or any(not isinstance(word, str) for word in words):
        raise ValueError("correct_data.jsonのcode_wrap_ignore_wordsは文字列の配列にしてください。")

    ignore_words: set[str] = _extract_code_wrap_ignore_words(correct_data)
    if not ignore_words:
        return _rule("rewrite_style", "DEFAULT_CODE_WRAP_IGNORE_WORDS").copy()

    return ignore_words


def _find_correct_data_path() -> Path | None:
    for base_path in _candidate_correct_data_dirs():
        correct_data_path: Path = base_path / CORRECT_DATA_FILE_NAME
        if correct_data_path.exists():
            return correct_data_path

    return None


def _candidate_correct_data_dirs() -> list[Path]:
    candidate_dirs: list[Path] = []
    if getattr(sys, "frozen", False):
        candidate_dirs.append(Path(sys.executable).resolve().parent)

    candidate_dirs.append(Path(__file__).resolve().parent)
    candidate_dirs.append(Path.cwd())
    return candidate_dirs


def _extract_code_wrap_ignore_words(correct_data: Any) -> set[str]:
    if not isinstance(correct_data, dict):
        return set()

    raw_words: list[Any] = correct_data.get("code_wrap_ignore_words", [])
    if not isinstance(raw_words, list):
        return set()

    return {
        word.strip().casefold()
        for word in raw_words
        if isinstance(word, str) and word.strip()
    }


def _normalize_heading_blocks(save_file: str) -> str:
    found_first_heading = False

    def replace_heading(heading_match: re.Match[str]) -> str:
        nonlocal found_first_heading

        level = int(heading_match.group(1))
        attrs = heading_match.group(2) or ""
        text = heading_match.group(3)

        if not found_first_heading:
            found_first_heading = True
            return _create_heading_block(2, attrs, text)

        if level == 2:
            return _create_heading_block(3, attrs, text)

        return heading_match.group(0)

    return _rule("rewrite_style", "HEADING_BLOCK_PATTERN").sub(
        replace_heading, save_file
    )


def _create_heading_block(level: int, attrs: str, text: str) -> str:
    anchor_match = re.search(
        _rule("rewrite_style", "create_heading_block_pattern_1"), attrs, re.IGNORECASE
    )
    anchor = anchor_match.group(1) if anchor_match else None
    block_attrs: dict[str, int | str] = {"level": level}
    if anchor:
        block_attrs["anchor"] = anchor
    encoded_attrs = json.dumps(block_attrs, ensure_ascii=False, separators=(",", ":"))
    return _template(
        "rewrite_style",
        "create_heading_block",
        encoded_attrs=encoded_attrs,
        level=level,
        attrs=attrs,
        text=text,
    )


def _rewrite_paragraph_block(
    paragraph_match: re.Match[str],
    code_wrap_ignore_words: set[str],
    preserve_breaks: bool = False,
) -> str:
    start_comment: str | Any = paragraph_match.group(1)
    start_tag: str | Any = paragraph_match.group(2)
    body: str | Any = paragraph_match.group(3)
    end_tag: str | Any = paragraph_match.group(4)
    end_comment: str | Any = paragraph_match.group(5)
    rewritten_body: str = _rewrite_paragraph_body(
        body, code_wrap_ignore_words, preserve_breaks
    )
    return f"{start_comment}{start_tag}{rewritten_body}{end_tag}{end_comment}"


def _rewrite_paragraph_body(
    body: str, code_wrap_ignore_words: set[str], preserve_breaks: bool = False
) -> str:
    rewritten_lines: list[str] = []
    found_first_text_line = False

    for line in body.splitlines():
        if line.strip() and found_first_text_line and not preserve_breaks:
            line: str = _remove_leading_spaces(line)
        elif line.strip():
            found_first_text_line = True
        rewritten_lines.append(
            _rewrite_paragraph_line(line, code_wrap_ignore_words, preserve_breaks)
        )

    return "\n".join(rewritten_lines)


def _remove_leading_spaces(line: str) -> str:
    return _rule("rewrite_style", "LEADING_SPACE_PATTERN").sub("", line)


def _rewrite_paragraph_line(
    line: str, code_wrap_ignore_words: set[str], preserve_breaks: bool = False
) -> str:
    trailing_break = ""
    break_match: re.Match[str] | None = _rule(
        "rewrite_style", "TRAILING_BREAKS_PATTERN"
    ).search(line)
    if break_match:
        # 新規生成HTMLのソース改行を理由に、表示上のBR数を変えないようにします。
        trailing_break: str = (
            break_match.group(0)
            if preserve_breaks
            else _select_line_break(line[: break_match.start()])
        )
        line = line[: break_match.start()]

    rewritten_line: str = _rewrite_inline_code_scope(line)
    rewritten_line = _wrap_alphabet_text(rewritten_line, code_wrap_ignore_words)
    return f"{rewritten_line}{trailing_break}"


def _rewrite_inline_code_scope(line: str) -> str:
    def replace_code(code_match: re.Match[str]) -> str:
        code_body: str | Any = code_match.group(1)
        escaped_end_index: int | Any = code_body.find("&gt;")
        if escaped_end_index == -1:
            return code_match.group(0)

        code_text: str | Any = code_body[: escaped_end_index + len("&gt;")]
        description_text: str | Any = code_body[escaped_end_index + len("&gt;") :]
        if not description_text.strip() or "&lt;" in description_text:
            return code_match.group(0)

        return _template(
            "rewrite_style",
            "replace_code",
            code_text=code_text,
            description_text=description_text,
        )

    return re.sub(
        _rule("rewrite_style", "rewrite_inline_code_scope_pattern_1"),
        replace_code,
        line,
        flags=re.IGNORECASE | re.DOTALL,
    )


def _wrap_alphabet_text(line: str, code_wrap_ignore_words: set[str]) -> str:
    parts: list[str | Any] = _rule(
        "rewrite_style", "PROTECTED_INLINE_HTML_PATTERN"
    ).split(line)
    return "".join(
        part
        if _rule("rewrite_style", "PROTECTED_INLINE_HTML_PATTERN").fullmatch(part)
        else _wrap_text_part(
            part,
            code_wrap_ignore_words,
        )
        for part in parts
    )


def _wrap_text_part(text: str, code_wrap_ignore_words: set[str]) -> str:
    placeholders: dict[str, str] = {}

    def save_escaped_tag(tag_match: re.Match[str]) -> str:
        placeholder = f"\x00{len(placeholders)}\x00"
        placeholders[placeholder] = _template(
            "rewrite_style", "save_escaped_tag", value_1=tag_match.group(1)
        )
        return placeholder

    text = _rule("rewrite_style", "ESCAPED_TAG_EXAMPLE_PATTERN").sub(
        save_escaped_tag, text
    )
    text = _rule("rewrite_style", "ALPHABET_WORD_PATTERN").sub(
        lambda word_match: _wrap_alphabet_word(
            word_match,
            code_wrap_ignore_words,
        ),
        text,
    )

    for placeholder, code_html in placeholders.items():
        text = text.replace(placeholder, code_html)

    return text


def _wrap_alphabet_word(
    word_match: re.Match[str], code_wrap_ignore_words: set[str]
) -> str:
    word = word_match.group(0)
    if word.casefold() in code_wrap_ignore_words:
        return word

    return _template("rewrite_style", "wrap_alphabet_word", word=word)


def _select_line_break(line_without_break: str) -> str:
    tail_text = _text_after_last_code(line_without_break)
    if _rule("rewrite_style", "JAPANESE_TEXT_PATTERN").search(tail_text):
        return _template("rewrite_style", "select_line_break_2")

    return _template("rewrite_style", "select_line_break")


def _text_after_last_code(line: str) -> str:
    code_end_index = line.lower().rfind(
        _template("rewrite_style", "text_after_last_code")
    )
    if code_end_index == -1:
        return re.sub(
            _rule("rewrite_style", "text_after_last_code_pattern_2"), "", line
        )

    return re.sub(
        _rule("rewrite_style", "text_after_last_code_pattern_1"),
        "",
        line[
            code_end_index + len(_template("rewrite_style", "text_after_last_code_2")) :
        ],
    )


def __getattr__(name: str) -> Any:
    """JSONの変換辞書を読み込みます。"""
    return _rule("rewrite_style", name)
