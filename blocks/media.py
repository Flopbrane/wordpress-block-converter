"""メディアをWordPress Gutenberg向けHTMLに変換するモジュールです。"""

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

import json
from html import escape

from dictionaries.rule_loader import render_template as _template


def create_video_block(src: str) -> str:
    """動画ファイルURLをWordPress Gutenbergのvideoブロックに変換します。"""
    safe_src: str = escape(src.strip(), quote=True)
    attribute_text: str = json.dumps(
        {"src": src.strip()}, ensure_ascii=False, separators=(",", ":")
    )
    return _template(
        "blocks.media",
        "create_video_block",
        attribute_text=attribute_text,
        safe_src=safe_src,
    )


def create_audio_block(src: str) -> str:
    """音声ファイルURLをWordPress Gutenbergのaudioブロックに変換します。"""
    safe_src: str = escape(src.strip(), quote=True)
    attribute_text: str = json.dumps(
        {"src": src.strip()}, ensure_ascii=False, separators=(",", ":")
    )
    return _template(
        "blocks.media",
        "create_audio_block",
        attribute_text=attribute_text,
        safe_src=safe_src,
    )


def create_file_block(url: str) -> str:
    """ファイルURLをWordPress Gutenbergのfileブロックに変換します。"""
    safe_url: str = escape(url.strip(), quote=True)
    file_name: str = url.strip().rstrip("/").split("/")[-1] or "download"
    safe_file_name: str = escape(file_name)
    attribute_text: str = json.dumps(
        {"href": url.strip()}, ensure_ascii=False, separators=(",", ":")
    )
    return _template(
        "blocks.media",
        "create_file_block",
        attribute_text=attribute_text,
        safe_url=safe_url,
        safe_file_name=safe_file_name,
    )
