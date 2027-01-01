"""ポータブルな初期フォルダー設定を検証する。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from config import default_open_folder


@pytest.mark.parametrize("value", [None, 5, [], {}, "", "   ", "missing", "\x00"])
def test_invalid_folder_keeps_dialog_default(tmp_path: Path, value: object) -> None:
    load_file_path = tmp_path / "config.json"
    load_file_path.write_text(json.dumps({"default_open_folder": value}), encoding="utf-8")
    assert default_open_folder(load_file_path) is None


@pytest.mark.parametrize("load_data", [b"{", b"[]", b"\xff", b"{}"])
def test_unreadable_or_empty_config_keeps_default(tmp_path: Path, load_data: bytes) -> None:
    load_file_path = tmp_path / "config.json"
    load_file_path.write_bytes(load_data)
    assert default_open_folder(load_file_path) is None
    assert load_file_path.read_bytes() == load_data


def test_missing_config_is_not_created(tmp_path: Path) -> None:
    load_file_path = tmp_path / "config.json"
    assert default_open_folder(load_file_path) is None
    assert not load_file_path.exists()


@pytest.mark.parametrize("relative", [True, False])
def test_folder_uses_config_location(tmp_path: Path, relative: bool) -> None:
    folder = tmp_path / "教材"
    folder.mkdir()
    load_file_path = tmp_path / "config.json"
    value = "教材" if relative else str(folder)
    load_file_path.write_text(json.dumps({"default_open_folder": value}), encoding="utf-8-sig")
    assert default_open_folder(load_file_path) == str(folder)
    load_file_path.write_text(json.dumps({"default_open_folder": str(load_file_path)}), encoding="utf-8")
    assert default_open_folder(load_file_path) is None
