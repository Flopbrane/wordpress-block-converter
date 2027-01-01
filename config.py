"""実行ファイルの隣に置くポータブル設定を読み込む。"""

from __future__ import annotations

import json
from pathlib import Path

from portable_runtime import app_base_dir


def default_open_folder(load_file_path: Path | None = None) -> str | None:
    """開く画面の開始フォルダーを返す。無効な設定は従来の動作に戻す。"""
    load_file_path = load_file_path or app_base_dir() / "config.json"
    try:
        load_data = json.loads(load_file_path.read_text(encoding="utf-8-sig"))
        if not isinstance(load_data, dict):
            return None
        value = load_data.get("default_open_folder", "")
        if not isinstance(value, str) or not value.strip():
            return None
        folder = Path(value).expanduser()
        if not folder.is_absolute():
            folder = load_file_path.parent / folder
        return str(folder.resolve()) if folder.is_dir() else None
    except (OSError, ValueError, RuntimeError):
        return None
