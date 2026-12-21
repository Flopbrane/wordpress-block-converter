"""標準MarkdownのHTML出力にもJSONのひな型を使います。"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from markdown_it.common.utils import escapeHtml
from markdown_it.renderer import RendererHTML
from markdown_it.token import Token

from dictionaries.rule_loader import REPLACE_BLOCKS, load_json, render_template


class EditableMarkdownRenderer(RendererHTML):
    """構文解析はmarkdown-it-pyに任せ、出力タグを差し替えます。"""

    def renderToken(
        self, tokens: Sequence[Token], idx: int, options: Any, env: Any
    ) -> str:
        token = tokens[idx]
        if token.hidden:
            return ""
        before = (
            "\n"
            if token.block and token.nesting != -1 and idx and tokens[idx - 1].hidden
            else ""
        )
        newline = token.block
        if token.block and token.nesting == 1 and idx + 1 < len(tokens):
            following = tokens[idx + 1]
            if (
                following.type == "inline"
                or following.hidden
                or (following.nesting == -1 and following.tag == token.tag)
            ):
                newline = False
        templates = load_json(REPLACE_BLOCKS)["markdown_tokens"]
        kind = (
            "close" if token.nesting == -1 else "void" if token.nesting == 0 else "open"
        )
        name = token.type if token.type in templates else kind
        html = render_template(
            "markdown_tokens",
            name,
            tag=token.tag,
            attributes=self.renderAttrs(token),
            slash=" /" if token.nesting == 0 and options["xhtmlOut"] else "",
        )
        return before + html + ("\n" if newline else "")

    def code_inline(
        self, tokens: Sequence[Token], idx: int, options: Any, env: Any
    ) -> str:
        token = tokens[idx]
        return render_template(
            "markdown_tokens",
            "code_inline",
            attributes=self.renderAttrs(token),
            content=escapeHtml(token.content),
        )

    def hardbreak(
        self, tokens: Sequence[Token], idx: int, options: Any, env: Any
    ) -> str:
        return render_template(
            "markdown_tokens", "hardbreak", slash=" /" if options["xhtmlOut"] else ""
        )

    def softbreak(
        self, tokens: Sequence[Token], idx: int, options: Any, env: Any
    ) -> str:
        return self.hardbreak(tokens, idx, options, env) if options["breaks"] else "\n"
