"""Hi-Security Mode用のHTML安全化フィルターです。"""

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

import json
import re
from html import escape, unescape
from html.parser import HTMLParser
from typing import Any

import dictionaries.hi_security_dict as hi_security_rules
from blocks.anchor import is_valid_anchor
from converters.safe_output import is_safe_url, validate_safe_output
from dictionaries.rule_loader import get_rule as _rule
from dictionaries.rule_loader import render_template as _template


def apply_hi_security_filter(save_file: str) -> str:
    """変換後HTMLを、制限の強いWordPress向けの安全HTMLに整えます。"""
    save_file = _rule(
        "converters.hi_security_filter", "EXPLICIT_LINE_BREAK_PATTERN"
    ).sub(
        _template("converters.hi_security_filter", "apply_hi_security_filter"),
        save_file,
    )
    save_file = _rule(
        "converters.hi_security_filter", "UNSAFE_MARKDOWN_LINK_PATTERN"
    ).sub("", save_file)
    save_file = _rule("converters.hi_security_filter", "EMBED_BLOCK_PATTERN").sub(
        _convert_embed_block_to_link, save_file
    )
    save_file = _rule("converters.hi_security_filter", "HEADING_BLOCK_PATTERN").sub(
        _normalize_heading_block, save_file
    )
    save_file = _rule(
        "converters.hi_security_filter", "PARAGRAPH_SEPARATOR_PATTERN"
    ).sub(_create_separator_block, save_file)
    save_file = _rule("converters.hi_security_filter", "CODE_BLOCK_PATTERN").sub(
        _convert_short_code_block_to_paragraph, save_file
    )
    parser = HiSecurityHTMLFilter()
    parser.feed(save_file)
    parser.close()
    return validate_safe_output(parser.get_html().strip())


def _convert_embed_block_to_link(embed_match: re.Match[str]) -> str:
    url: str = embed_match.group(1).strip()
    safe_url: str = escape(url, quote=True)
    return _template(
        "converters.hi_security_filter",
        "convert_embed_block_to_link",
        safe_url=safe_url,
    )


def _normalize_heading_block(heading_match: re.Match[str]) -> str:
    heading_level = _normalize_heading_level(int(heading_match.group(1)))
    attrs = _normalize_heading_attrs(heading_match.group(2) or "")
    heading_text = heading_match.group(3)
    anchor_match = re.search(
        _rule("converters.hi_security_filter", "normalize_heading_block_pattern_1"),
        attrs,
        re.IGNORECASE,
    )
    block_attributes: dict[str, int | str] = {"level": heading_level}
    if anchor_match and is_valid_anchor(anchor_match.group(1)):
        block_attributes["anchor"] = anchor_match.group(1)
    encoded_attributes = json.dumps(
        block_attributes, ensure_ascii=False, separators=(",", ":")
    )
    return _template(
        "converters.hi_security_filter",
        "normalize_heading_block",
        encoded_attributes=encoded_attributes,
        heading_level=heading_level,
        attrs=attrs,
        heading_text=heading_text,
    )


def _normalize_heading_level(level: int) -> int:
    if level <= 2:
        return 2
    if level >= 5:
        return 5
    return level


def _normalize_heading_attrs(attrs: str) -> str:
    if not attrs.strip():
        return _template("converters.hi_security_filter", "normalize_heading_attrs")

    class_match = re.search(
        _rule("converters.hi_security_filter", "normalize_heading_attrs_pattern_1"),
        attrs,
        re.IGNORECASE,
    )
    if not class_match:
        return _template(
            "converters.hi_security_filter", "normalize_heading_attrs_2", attrs=attrs
        )

    class_values = class_match.group(1).split()
    if "wp-block-heading" in class_values:
        return attrs

    class_values.append("wp-block-heading")
    new_class = _template(
        "converters.hi_security_filter",
        "normalize_heading_attrs_new_class",
        value_1=" ".join(class_values),
    )
    return attrs[: class_match.start()] + new_class + attrs[class_match.end() :]


def _create_separator_block(_separator_match: re.Match[str]) -> str:
    return _template("converters.hi_security_filter", "create_separator_block")


def _convert_short_code_block_to_paragraph(code_match: re.Match[str]) -> str:
    code_text: str = code_match.group(1).strip()
    if not _should_convert_code_to_paragraph(code_text):
        return code_match.group(0)

    code_lines = [
        _template(
            "converters.hi_security_filter",
            "convert_short_code_block_to_paragraph_2",
            value_1=escape(unescape(line.strip()), quote=False),
        )
        for line in code_text.splitlines()
        if line.strip()
    ]
    return _template(
        "converters.hi_security_filter",
        "convert_short_code_block_to_paragraph",
        value_1=_template(
            "converters.hi_security_filter", "convert_short_code_block_to_paragraph_3"
        ).join(code_lines),
    )


def _should_convert_code_to_paragraph(code_text: str) -> bool:
    clean_lines: list[str] = [
        line.strip() for line in code_text.splitlines() if line.strip()
    ]
    if not clean_lines or len(clean_lines) > hi_security_rules.SHORT_CODE_MAX_LINES:
        return False

    return any(_looks_like_html_tag_example(line) for line in clean_lines)


def _looks_like_html_tag_example(line: str) -> bool:
    plain_line: str = unescape(line)
    return bool(
        re.search(
            _rule(
                "converters.hi_security_filter", "looks_like_html_tag_example_pattern_1"
            ),
            plain_line,
        )
    )


class HiSecurityHTMLFilter(HTMLParser):
    """許可タグと安全な属性だけを残すHTMLParserです。"""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self._parts: list[str] = []
        self._drop_content_depth: int = 0
        self._open_tags: list[str] = []
        self._open_block_comments: list[str] = []
        self._custom_html_starts: list[int] = []

    def get_html(self) -> str:
        """安全化したHTMLを返します。"""
        return "".join(self._parts)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        clean_tag = _normalize_tag(tag)

        if self._drop_content_depth:
            self._drop_content_depth += int(
                clean_tag in hi_security_rules.DROP_CONTENT_TAGS
            )
            return

        if clean_tag in hi_security_rules.DROP_CONTENT_TAGS:
            self._drop_content_depth = 1
            return

        if clean_tag in hi_security_rules.BLOCKED_TAGS:
            return

        output_tag = _map_heading_tag(clean_tag)
        if output_tag not in hi_security_rules.ALLOWED_TAGS:
            return

        clean_attrs = _filter_attributes(output_tag, attrs)
        if output_tag == "a" and not (
            _has_attribute(clean_attrs, "href") or _has_attribute(clean_attrs, "id")
        ):
            return
        if output_tag == "img" and not _has_attribute(clean_attrs, "src"):
            return

        self._parts.append(_build_start_tag(output_tag, clean_attrs))

        if output_tag != "br":
            self._open_tags.append(output_tag)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        clean_tag = _normalize_tag(tag)

        if self._drop_content_depth or clean_tag in hi_security_rules.DROP_CONTENT_TAGS:
            return

        if clean_tag in hi_security_rules.BLOCKED_TAGS:
            return

        output_tag = _map_heading_tag(clean_tag)
        if output_tag not in hi_security_rules.ALLOWED_TAGS:
            return

        clean_attrs = _filter_attributes(output_tag, attrs)
        if output_tag == "img" and not _has_attribute(clean_attrs, "src"):
            return

        if output_tag in {"br", "hr", "img"}:
            self._parts.append(_build_start_tag(output_tag, clean_attrs))

    def handle_endtag(self, tag: str) -> None:
        clean_tag = _normalize_tag(tag)

        if self._drop_content_depth:
            if clean_tag in hi_security_rules.DROP_CONTENT_TAGS:
                self._drop_content_depth -= 1
            return

        if clean_tag in hi_security_rules.BLOCKED_TAGS:
            return

        output_tag = _map_heading_tag(clean_tag)
        if (
            output_tag in hi_security_rules.ALLOWED_TAGS
            and output_tag in self._open_tags
        ):
            self._parts.append(
                _template(
                    "converters.hi_security_filter",
                    "handle_endtag",
                    output_tag=output_tag,
                )
            )
            self._open_tags.remove(output_tag)

    def handle_data(self, data: str) -> None:
        if not self._drop_content_depth:
            self._parts.append(escape(data))

    def handle_entityref(self, name: str) -> None:
        if not self._drop_content_depth:
            self._parts.append(f"&{name};")

    def handle_charref(self, name: str) -> None:
        if not self._drop_content_depth:
            self._parts.append(f"&#{name};")

    def handle_comment(self, data: str) -> None:
        if self._drop_content_depth:
            return

        if re.fullmatch(
            _rule("converters.hi_security_filter", "handle_comment_pattern_1"),
            data,
            re.IGNORECASE,
        ):
            self._custom_html_starts.append(len(self._parts))
            return
        if re.fullmatch(
            _rule("converters.hi_security_filter", "handle_comment_pattern_2"),
            data,
            re.IGNORECASE,
        ):
            if self._custom_html_starts:
                start = self._custom_html_starts.pop()
                content = "".join(self._parts[start:])
                if re.search(
                    _rule("converters.hi_security_filter", "handle_comment_pattern_3"),
                    content,
                    re.IGNORECASE,
                ):
                    self._parts.insert(
                        start,
                        _template("converters.hi_security_filter", "handle_comment_3"),
                    )
                    self._parts.append(
                        _template("converters.hi_security_filter", "handle_comment_4")
                    )
            return

        start_match = _rule(
            "converters.hi_security_filter", "SAFE_BLOCK_START_COMMENT_PATTERN"
        ).match(data)
        if start_match and _is_safe_block_attributes(
            start_match.group(1), start_match.group(2)
        ):
            block_name = start_match.group(1)
            self._open_block_comments.append(block_name)
            self._parts.append(
                _template("converters.hi_security_filter", "handle_comment", data=data)
            )
            return

        end_match = _rule(
            "converters.hi_security_filter", "SAFE_BLOCK_END_COMMENT_PATTERN"
        ).match(data)
        if not end_match:
            return

        block_name = end_match.group(1)
        if block_name in self._open_block_comments:
            self._parts.append(
                _template(
                    "converters.hi_security_filter", "handle_comment_2", data=data
                )
            )
            self._open_block_comments.remove(block_name)


def _is_safe_block_attributes(block_name: str, attributes_text: str | None) -> bool:
    """安全モードで残せるコアブロック属性だけを許可します。"""
    if attributes_text is None:
        return True
    try:
        attributes = json.loads(attributes_text)
    except json.JSONDecodeError:
        return False
    if not isinstance(attributes, dict):
        return False
    if block_name == "heading":
        return (
            bool(attributes)
            and set(attributes) <= {"level", "anchor"}
            and all(
                (name == "level" and type(value) is int and 2 <= value <= 5)
                or (
                    name == "anchor"
                    and isinstance(value, str)
                    and is_valid_anchor(value)
                )
                for name, value in attributes.items()
            )
        )
    if block_name == "paragraph":
        return (
            set(attributes) == {"anchor"}
            and isinstance(attributes["anchor"], str)
            and is_valid_anchor(attributes["anchor"])
        )
    if block_name == "list":
        return attributes == {"ordered": True}
    return False


def _normalize_tag(tag: str) -> str:
    return tag.lower().strip()


def _map_heading_tag(tag: str) -> str:
    return _rule("converters.hi_security_filter", "HEADING_LEVEL_MAP").get(tag, tag)


def _filter_attributes(
    tag: str,
    attrs: list[tuple[str, str | None]],
) -> list[tuple[str, str]]:
    allowed_attributes = hi_security_rules.ALLOWED_ATTRIBUTES_BY_TAG.get(tag, set())
    clean_attrs: list[tuple[str, str]] = []

    for name, value in attrs:
        clean_name = name.lower().strip()
        clean_value = (value or "").strip()

        if clean_name in {"href", "src"} and not is_safe_url(
            value or "", image=clean_name == "src"
        ):
            continue

        if clean_name in hi_security_rules.BLOCKED_ATTRIBUTES:
            continue

        if clean_name not in allowed_attributes:
            continue

        if clean_name == "href" and not _is_allowed_url(
            clean_value, hi_security_rules.ALLOWED_HREF_PREFIXES
        ):
            continue

        if clean_name == "src" and not _is_allowed_url(
            clean_value, hi_security_rules.ALLOWED_SRC_PREFIXES
        ):
            continue

        if clean_name == "target" and clean_value != "_blank":
            continue

        clean_attrs.append((clean_name, clean_value))

    if tag == "a":
        clean_attrs = _ensure_noopener(clean_attrs)

    return clean_attrs


def _has_attribute(attrs: list[tuple[str, str]], name: str) -> bool:
    return any(attr_name == name for attr_name, _ in attrs)


def _is_allowed_url(url: str, allowed_prefixes: tuple[str, ...]) -> bool:
    lower_url = url.lower()
    if not is_safe_url(
        url, image=allowed_prefixes == hi_security_rules.ALLOWED_SRC_PREFIXES
    ):
        return False
    if lower_url.startswith(hi_security_rules.BLOCKED_URL_PREFIXES):
        return False

    return lower_url.startswith(allowed_prefixes)


def _ensure_noopener(attrs: list[tuple[str, str]]) -> list[tuple[str, str]]:
    has_blank_target = any(
        name == "target" and value == "_blank" for name, value in attrs
    )
    if not has_blank_target:
        return attrs

    for index, (name, value) in enumerate(attrs):
        if name != "rel":
            continue

        rel_values = value.split()
        if "noopener" not in rel_values:
            rel_values.append("noopener")
        attrs[index] = (name, " ".join(rel_values))
        return attrs

    attrs.append(("rel", "noopener"))
    return attrs


def _build_start_tag(tag: str, attrs: list[tuple[str, str]]) -> str:
    if not attrs:
        return _template("converters.hi_security_filter", "build_start_tag_2", tag=tag)

    attr_text = " ".join(
        f'{name}="{escape(value, quote=True)}"' for name, value in attrs
    )
    return _template(
        "converters.hi_security_filter", "build_start_tag", tag=tag, attr_text=attr_text
    )


def __getattr__(name: str) -> Any:
    """JSONの変換辞書を読み込みます。"""
    return _rule("converters.hi_security_filter", name)
