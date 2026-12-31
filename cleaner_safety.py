"""削除補助ツールの範囲・記録・ファイル状態の検証。"""

from __future__ import annotations

import json
import os
import stat
from pathlib import Path, PureWindowsPath
from typing import Any

APP_NAME = "wp-converter"
# 原稿・出力・モデル・辞書・ログ・記録は自動削除しません。
DELETABLE_DIRECTORIES = (
    "runtime/venv",
    "modules/site-packages",
    "modules/wheels",
    "cache/pip",
    "cache/huggingface",
    "cache/torch",
    "cache/ultralytics",
    "cache/matplotlib",
    "cache/xdg",
)
MAX_RECORD_BYTES = 16 * 1024 * 1024


def checked_path(app_root: Path, path: Path) -> Path:
    """resolveでリンクの痕跡を消さず、祖先を含めて検査します。"""
    if not app_root.is_absolute() or not path.is_absolute():
        raise ValueError("Absolute paths are required.")
    if ".." in path.parts or ".." in app_root.parts:
        raise ValueError("Parent traversal is not allowed.")
    if app_root == Path(app_root.anchor) or app_root == Path.home():
        raise ValueError("Filesystem and home roots cannot be managed.")
    try:
        path.relative_to(app_root)
    except ValueError as error:
        raise ValueError("Path is outside the app folder.") from error
    for component in (*reversed(path.parents), path):
        try:
            info = component.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ValueError("Links and reparse points are not allowed.")
        if stat.S_ISREG(info.st_mode) and info.st_nlink != 1:
            raise ValueError("Hard-linked files are not allowed.")
    if not app_root.is_dir():
        raise ValueError("App folder must be an existing directory.")
    return path


def record_path(app_root: Path, value: Any) -> Path:
    if not isinstance(value, str) or not value or "\x00" in value:
        raise ValueError("Invalid recorded path.")
    windows_path = PureWindowsPath(value)
    if (
        ".." in windows_path.parts
        or windows_path.drive.startswith("\\")
        or (os.name != "nt" and "\\" in value)
    ):
        raise ValueError("Invalid recorded path syntax.")
    path = Path(value)
    # Windowsの代替データストリームやドライブ相対指定も拒否します。
    if any(":" in part for part in path.parts[1:]):
        raise ValueError("Alternate data streams are not allowed.")
    return checked_path(app_root, path)


def read_record(app_root: Path, name: str) -> dict[str, Any]:
    load_file_path = checked_path(app_root, app_root / "install_records" / name)
    if not load_file_path.is_file() or load_file_path.stat().st_size > MAX_RECORD_BYTES:
        raise ValueError("Installation record is missing or too large.")
    try:
        with load_file_path.open("rb") as load_file:
            load_data = load_file.read(MAX_RECORD_BYTES + 1)
        if len(load_data) > MAX_RECORD_BYTES:
            raise ValueError("Installation record is too large.")
        data = json.loads(load_data.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError) as error:
        raise ValueError("Invalid installation record JSON.") from error
    if (
        not isinstance(data, dict)
        or data.get("app_name") != APP_NAME
        or data.get("schema_version") != "1.0"
    ):
        raise ValueError("Installation record identity or schema is invalid.")
    return data


def file_records(data: dict[str, Any], key: str) -> dict[Path, dict[str, Any]]:
    items = data.get(key)
    if not isinstance(items, list):
        raise TypeError("Installation file records must be a list.")
    records: dict[Path, dict[str, Any]] = {}
    for item in items:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("path"), str)
            or not item["path"]
            or "\x00" in item["path"]
            or type(item.get("size_bytes")) is not int
            or item["size_bytes"] < 0
            or not isinstance(item.get("mtime"), str)
            or not item["mtime"]
            or type(item.get("owned_by_this_app")) is not bool
            or type(item.get("delete_candidate")) is not bool
        ):
            raise ValueError("Invalid installation file record fields.")
        if "mtime_ns" in item and type(item["mtime_ns"]) is not int:
            raise ValueError("Installation mtime_ns must be an integer.")
        path = Path(item["path"])
        if path in records:
            raise ValueError("Duplicate installation file record.")
        records[path] = item
    return records


def file_signature(path: Path) -> tuple[int, int, int, int, int]:
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("Only individual regular files can be removed.")
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
