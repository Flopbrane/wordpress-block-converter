"""ビルド環境を検査し、配布に使用したバージョンを記録します。"""

from __future__ import annotations

import argparse
import json
import platform
import sys
from importlib.metadata import distributions, version
from pathlib import Path

# 2026-12-31に公式リリース情報を確認した系列。未確認の系列は自動採用しません。
MINIMUM_PYTHON = {(3, 12): (3, 12, 16), (3, 14): (3, 14, 11)}
BUILD_PACKAGES = {"markdown-it-py": "4.4.0", "pyinstaller": "6.22.2"}


def validate_python(python_version: tuple[int, int, int]) -> None:
    minimum = MINIMUM_PYTHON.get(python_version[:2])
    if minimum is None or python_version < minimum:
        raise ValueError(
            "ビルド用Pythonは3.12.16以上の3.12系、または3.14.11以上の3.14系を"
            "別venvで使用してください。既存venvは更新・削除しないでください。"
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
    if args.save_file_path:
        args.save_file_path.write_text(
            json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print(f"Build environment validated: Python {record['python']}")


if __name__ == "__main__":
    main()
