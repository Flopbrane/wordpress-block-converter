"""ファイルの読み込みと保存を担当するモジュールです。"""

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

import os
import stat
import tempfile
from pathlib import Path

MAX_TEXT_BYTES = 32 * 1024 * 1024
MAX_TEXT_CHARACTERS = 16 * 1024 * 1024


def validate_load_data(load_data: str) -> None:
    if (
        len(load_data) > MAX_TEXT_CHARACTERS
        or len(load_data.encode("utf-8")) > MAX_TEXT_BYTES
    ):
        raise ValueError("変換元テキストが読み込み上限を超えています。")


def validate_conversion_paths(
    load_file_path: str | Path, save_file_path: str | Path
) -> None:
    load_file_path, save_file_path = Path(load_file_path), Path(save_file_path)
    if load_file_path.resolve() == save_file_path.resolve() or (
        load_file_path.exists()
        and save_file_path.exists()
        and os.path.samefile(load_file_path, save_file_path)
    ):
        raise ValueError("変換元と保存先は別のファイルにしてください。")


def _validate_save_target(save_file_path: Path) -> None:
    try:
        info = save_file_path.lstat()
    except FileNotFoundError:
        return
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_nlink != 1
        or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise ValueError("保存先にはリンクではない通常ファイルを指定してください。")


def read_load_file(load_file_path: str | Path) -> str:
    """load_file_pathから変換元ファイルを読み込みます。"""
    load_file_path = Path(load_file_path)

    if not load_file_path.exists():
        raise FileNotFoundError(f"読み込みファイルが見つかりません: {load_file_path}")

    with load_file_path.open("rb") as load_file:
        load_data = load_file.read(MAX_TEXT_BYTES + 1)
    if len(load_data) > MAX_TEXT_BYTES:
        raise ValueError("変換元ファイルが読み込み上限を超えています。")
    text = load_data.decode("utf-8-sig")
    validate_load_data(text)
    return text


def write_save_file(
    save_file_path: str | Path,
    save_file: str,
    *,
    load_file_path: str | Path | None = None,
) -> None:
    """save_file_pathへ変換後ファイルを保存します。"""
    save_file_path = Path(save_file_path)
    if load_file_path is not None:
        validate_conversion_paths(load_file_path, save_file_path)
    _validate_save_target(save_file_path)
    save_file_path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".wpconv-", suffix=".tmp", dir=save_file_path.parent
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as save_data:
            save_data.write(save_file)
            save_data.flush()
            os.fsync(save_data.fileno())
        _validate_save_target(save_file_path)
        if load_file_path is not None:
            validate_conversion_paths(load_file_path, save_file_path)
        if save_file_path.exists():
            temporary_path.chmod(stat.S_IMODE(save_file_path.stat().st_mode))
        os.replace(temporary_path, save_file_path)
    finally:
        temporary_path.unlink(missing_ok=True)
