"""ビルド環境を検査し、配布に使用したバージョンを記録します。"""

from __future__ import annotations

import argparse
import json
import platform
import sys
from importlib.metadata import distributions, version
from pathlib import Path

# 3.12はWindows向け公式インストーラーの最終版を旧環境として維持。
LEGACY_PYTHON = (3, 12, 10)
PRIMARY_MINIMUM_PYTHON = (3, 14, 11)
BUILD_PACKAGES = {"markdown-it-py": "4.4.0", "pyinstaller": "6.22.2"}


def validate_python(python_version: tuple[int, int, int]) -> None:
    primary = python_version[:2] == (3, 14) and python_version >= PRIMARY_MINIMUM_PYTHON
    if python_version != LEGACY_PYTHON and not primary:
        raise ValueError(
            "ビルド用Pythonは3.12.10（旧環境）または3.14.11以上の3.14系"
            "（主力）を使用してください。既存venvは更新・削除しないでください。"
        )


def environment_record() -> dict:
    validate_python(sys.version_info[:3])
    if sys.version_info.releaselevel != "final":
        raise ValueError("配布には正式版Pythonを使用してください。")
    for name, expected in BUILD_PACKAGES.items():
        if version(name) != expected:
            raise ValueError(f"ビルド依存のバージョン不一致: {name}=={expected}")
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "packages": sorted(
            (
                {"name": item.metadata["Name"], "version": item.version}
                for item in distributions()
            ),
            key=lambda item: item["name"].casefold(),
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save-file-path", type=Path)
    args = parser.parse_args()
    record = environment_record()
    if sys.version_info[:3] == LEGACY_PYTHON:
        print(
            "注意: Python 3.12.10には後続のセキュリティ修正が含まれません。"
            "配布ビルドは可能な限り3.14.11以降で検証してください。",
            file=sys.stderr,
        )
    if args.save_file_path:
        args.save_file_path.write_text(
            json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print(f"Build environment validated: Python {record['python']}")


if __name__ == "__main__":
    main()
