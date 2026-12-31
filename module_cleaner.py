"""Dry-run-first cleaner for the wp-converter portable folder."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from cleaner_safety import (
    APP_NAME,
    DELETABLE_DIRECTORIES,
    checked_path,
    file_records,
    file_signature,
    read_record,
    record_path,
)


def default_app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent / "dist" / APP_NAME


def records_dir(app_root: Path) -> Path:
    return app_root / "install_records"


def log_path(app_root: Path) -> Path:
    return app_root / "logs" / "cleaner.log"


def append_log(app_root: Path, message: str) -> None:
    path = checked_path(app_root, log_path(app_root))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        path.read_text(encoding="utf-8") + message + "\n"
        if path.exists()
        else message + "\n",
        encoding="utf-8",
    )


def load_install_diff(app_root: Path) -> dict[str, Any]:
    path = checked_path(app_root, records_dir(app_root) / "install_diff.json")
    if not path.exists():
        return {
            "added_files": [],
            "added_pip_packages": [],
        }
    return read_record(app_root, "install_diff.json")


def is_inside(child_path: Path, parent_path: Path) -> bool:
    try:
        checked_path(parent_path, child_path)
    except (ValueError, OSError):
        return False
    return True


def delete_candidates(app_root: Path) -> list[Path]:
    checked_path(app_root, app_root)
    diff = load_install_diff(app_root)
    added = file_records(diff, "added_files")
    if not added:
        return []
    before = file_records(read_record(app_root, "pre_install_module.json"), "files")
    after = file_records(read_record(app_root, "after_install_module.json"), "files")
    candidates: list[Path] = []
    for recorded_path, item in added.items():
        if not item["owned_by_this_app"] or not item["delete_candidate"]:
            continue
        try:
            candidate_path = record_path(app_root, item["path"])
            relative = candidate_path.relative_to(app_root)
            if not any(
                relative.is_relative_to(folder) and relative != Path(folder)
                for folder in DELETABLE_DIRECTORIES
            ):
                raise ValueError("Path is not in an app cleanup directory.")
            installed = after.get(recorded_path)
            if recorded_path in before or installed is None:
                raise ValueError("File was not newly added by installation.")
            # 秒単位の表示用mtimeから精度を推定したり、現在値で補完したりしません。
            if (
                type(item.get("mtime_ns")) is not int
                or type(installed.get("mtime_ns")) is not int
            ):
                raise ValueError("High-precision installation timestamp is missing.")
            if not installed["owned_by_this_app"] or any(
                installed[key] != item[key]
                for key in ("path", "size_bytes", "mtime", "mtime_ns")
            ):
                raise ValueError("Installation records disagree.")
            signature = file_signature(candidate_path)
            if signature[2] != item["size_bytes"] or signature[3] != item["mtime_ns"]:
                raise ValueError("File has changed since installation.")
        except FileNotFoundError:
            continue
        except (ValueError, OSError) as error:
            # 入力本文やファイルの中身は記録しません。
            print(f"Skipped cleanup item: {error}", file=sys.stderr)
            continue
        candidates.append(candidate_path)
    return candidates


def write_report(app_root: Path, mode: str, candidates: list[Path]) -> None:
    report = {
        "app_name": APP_NAME,
        "mode": mode,
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "app_root": str(app_root),
        "candidates": [str(path) for path in candidates],
    }
    report_path = checked_path(app_root, records_dir(app_root) / "cleaner_report.json")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def scan(app_root: Path) -> int:
    candidates = delete_candidates(app_root)
    write_report(app_root, "scan", candidates)
    print(f"App folder: {app_root}")
    print(f"Delete candidates: {len(candidates)}")
    for candidate in candidates:
        print(candidate)
    return 0


def dry_run(app_root: Path) -> int:
    candidates = delete_candidates(app_root)
    write_report(app_root, "dry-run", candidates)
    print("Dry-run only. No files were deleted.")
    for candidate in candidates:
        print(candidate)
    return 0


def clean(app_root: Path, yes: bool) -> int:
    candidates = delete_candidates(app_root)
    signatures = {path: file_signature(path) for path in candidates}
    record_signatures = (
        {
            path: file_signature(checked_path(app_root, path))
            for path in (
                records_dir(app_root) / name
                for name in (
                    "install_diff.json",
                    "pre_install_module.json",
                    "after_install_module.json",
                )
            )
        }
        if candidates
        else {}
    )
    write_report(app_root, "dry-run", candidates)
    if not candidates:
        print("No delete candidates were found.")
        return 0

    print("The following files will be deleted:")
    for candidate in candidates:
        print(candidate)

    if not yes:
        answer = input("Type DELETE to continue: ")
        if answer != "DELETE":
            print("Cancelled.")
            return 1

    # 一覧を再構築するのは確認後の一度だけ。ファイル数に対する二乗負荷を避けます。
    try:
        allowed = set(delete_candidates(app_root))
    except (ValueError, TypeError, OSError) as error:
        print(f"Cleanup stopped: {error}", file=sys.stderr)
        return 1
    skipped = False
    for candidate in candidates:
        try:
            # 確認後に記録や対象が変更された場合も、安全側に中止します。
            if candidate not in allowed or any(
                file_signature(checked_path(app_root, path)) != signature
                for path, signature in record_signatures.items()
            ):
                raise ValueError("Cleanup candidate changed after preview.")
            checked_path(app_root, candidate)
            checked_path(app_root, log_path(app_root))
            if file_signature(candidate) != signatures[candidate]:
                raise ValueError("File changed after preview.")
            candidate.unlink()
            append_log(app_root, f"deleted: {candidate}")
        except (ValueError, TypeError, OSError) as error:
            skipped = True
            print(f"Cleanup stopped: {error}", file=sys.stderr)
            break

    print(
        "Cleanup stopped safely."
        if skipped
        else "Clean completed. Empty folders were kept."
    )
    return 1 if skipped else 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Clean only files recorded as added by this app."
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--scan", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--clean", action="store_true")
    parser.add_argument(
        "--yes", action="store_true", help="Skip DELETE prompt for clean mode."
    )
    parser.add_argument("--app-root", default=str(default_app_root()))
    args = parser.parse_args()

    app_root = Path(os.path.abspath(args.app_root))
    try:
        if args.scan:
            return scan(app_root)
        if args.dry_run:
            return dry_run(app_root)
        return clean(app_root, args.yes)
    except (ValueError, TypeError, OSError) as error:
        print(f"Cleanup refused: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
