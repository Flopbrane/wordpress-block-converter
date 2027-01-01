"""実データを使わず、削除境界と確認後の変更を検証します。"""

from __future__ import annotations

import json
import os
import stat
from pathlib import Path
from types import SimpleNamespace

import pytest

import cleaner_safety
import module_cleaner
from module_installer import build_diff, snapshot_files


def installed_files(
    app_root: Path, names: list[str], *, mtime_ns: int | None = None
) -> list[Path]:
    """既存インストーラーと同じ形式の前後記録を作ります。"""
    app_root.mkdir()
    before = {"schema_version": "1.0", "app_name": "wp-converter", "files": []}
    paths = [app_root / name for name in names]
    for path in paths:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("fixture", encoding="utf-8")
        if mtime_ns is not None:
            os.utime(path, ns=(mtime_ns, mtime_ns))
    after = {**before, "files": snapshot_files(app_root)}
    records = app_root / "install_records"
    records.mkdir()
    for name, data in (
        ("pre_install_module.json", before),
        ("after_install_module.json", after),
        ("install_diff.json", build_diff(before, after, app_root)),
    ):
        (records / name).write_text(json.dumps(data), encoding="utf-8")
    return paths


def test_only_allowlisted_individual_files_are_deleted(tmp_path):
    app_root = tmp_path / "app"
    paths = installed_files(
        app_root,
        [
            "cache/pip/package.whl",
            "modules/wheels/package.whl",
            "data/input/draft.md",
            "data/output/article.wp_html",
            "models/custom/model.bin",
            "dictionaries/custom.json",
        ],
    )
    assert module_cleaner.dry_run(app_root) == 0
    assert all(path.exists() for path in paths)
    assert module_cleaner.clean(app_root, yes=True) == 0
    assert all(not path.exists() for path in paths[:2])
    assert all(path.exists() for path in paths[2:])
    assert paths[0].parent.is_dir()
    assert module_cleaner.delete_candidates(app_root) == []


def test_same_size_edit_within_recorded_second_is_preserved(tmp_path):
    app_root = tmp_path / "app"
    original_ns = 1_800_000_000_100_000_000
    [path] = installed_files(app_root, ["cache/pip/package.whl"], mtime_ns=original_ns)
    path.write_text("changed", encoding="utf-8")
    changed_ns = original_ns + 100_000_000
    os.utime(path, ns=(changed_ns, changed_ns))
    assert changed_ns // 1_000_000_000 == original_ns // 1_000_000_000
    assert module_cleaner.clean(app_root, yes=True) == 0
    assert path.read_text(encoding="utf-8") == "changed"


def test_missing_high_precision_timestamp_preserves_legacy_files(tmp_path):
    app_root = tmp_path / "app"
    [path] = installed_files(app_root, ["cache/pip/package.whl"])
    for name, key in (
        ("install_diff.json", "added_files"),
        ("after_install_module.json", "files"),
    ):
        record_path = app_root / "install_records" / name
        original = record_path.read_text(encoding="utf-8")
        data = json.loads(original)
        data[key][0].pop("mtime_ns")
        record_path.write_text(json.dumps(data), encoding="utf-8")
        assert module_cleaner.delete_candidates(app_root) == []
        assert module_cleaner.clean(app_root, yes=True) == 0
        assert path.read_text(encoding="utf-8") == "fixture"
        record_path.write_text(original, encoding="utf-8")


def test_noninteger_installation_timestamp_is_rejected(tmp_path):
    app_root = tmp_path / "app"
    [path] = installed_files(app_root, ["cache/pip/package.whl"])
    record_path = app_root / "install_records/install_diff.json"
    original = record_path.read_text(encoding="utf-8")
    for invalid in (True, 1.5, "1000000000"):
        data = json.loads(original)
        data["added_files"][0]["mtime_ns"] = invalid
        record_path.write_text(json.dumps(data), encoding="utf-8")
        with pytest.raises(ValueError, match="mtime_ns"):
            module_cleaner.delete_candidates(app_root)
        assert path.read_text(encoding="utf-8") == "fixture"


def test_root_outside_traversal_and_directory_records_are_rejected(tmp_path):
    app_root = tmp_path / "app"
    [path] = installed_files(app_root, ["cache/pip/package.whl"])
    for target in (
        app_root,
        tmp_path,
        app_root / "cache/pip",
        app_root / "cache/pip/../pip/package.whl",
    ):
        with pytest.raises(ValueError):
            cleaner_safety.record_path(
                app_root, str(target)
            ) if ".." in target.parts else _require_candidate(app_root, target)
    for target in (
        "",
        "cache/pip/package.whl",
        str(path) + ":stream",
        "C:relative",
        "\\\\host\\share\\file",
    ):
        with pytest.raises(ValueError):
            cleaner_safety.record_path(app_root, target)
    assert path.exists()


def _require_candidate(app_root, target):
    cleaner_safety.checked_path(app_root, target)
    cleaner_safety.file_signature(target)


def test_malformed_record_is_rejected_and_original_survives(tmp_path):
    app_root = tmp_path / "app"
    [path] = installed_files(app_root, ["cache/pip/package.whl"])
    load_file_path = app_root / "install_records/install_diff.json"
    original = json.loads(load_file_path.read_text())
    invalid = [
        [],
        {**original, "app_name": "other"},
        {**original, "added_files": "wrong"},
    ]
    bad_flag = json.loads(json.dumps(original))
    bad_flag["added_files"][0]["delete_candidate"] = "true"
    invalid.append(bad_flag)
    for data in invalid:
        load_file_path.write_text(json.dumps(data))
        with pytest.raises((TypeError, ValueError)):
            module_cleaner.delete_candidates(app_root)
        assert path.exists()


def test_before_and_after_records_are_required_for_ownership(tmp_path):
    app_root = tmp_path / "app"
    [path] = installed_files(app_root, ["cache/pip/package.whl"])
    records = app_root / "install_records"
    before_path = records / "pre_install_module.json"
    after = json.loads((records / "after_install_module.json").read_text())
    before_path.write_text(json.dumps(after))
    assert module_cleaner.delete_candidates(app_root) == []
    before_path.unlink()
    with pytest.raises(ValueError):
        module_cleaner.delete_candidates(app_root)
    assert path.exists()


def test_file_symlinks_are_rejected(tmp_path, make_symlink):
    app_root = tmp_path / "app"
    [path] = installed_files(app_root, ["cache/pip/package.whl"])
    outside = tmp_path / "outside"
    outside.write_text("keep")
    path.unlink()
    make_symlink(path, outside)
    assert module_cleaner.delete_candidates(app_root) == []
    assert outside.read_text() == "keep"


def test_hardlinks_are_rejected(tmp_path):
    app_root = tmp_path / "app"
    [path] = installed_files(app_root, ["cache/pip/package.whl"])
    outside = tmp_path / "outside"
    outside.write_text("keep")
    path.unlink()
    path.hardlink_to(outside)
    assert module_cleaner.delete_candidates(app_root) == []
    assert outside.read_text() == "keep"


def test_linked_ancestors_are_rejected(tmp_path, make_symlink):
    app_root = tmp_path / "app"
    [path] = installed_files(app_root, ["cache/pip/package.whl"])
    path.unlink()
    path.parent.rmdir()
    make_symlink(path.parent, tmp_path)
    assert module_cleaner.delete_candidates(app_root) == []


def test_linked_app_root_is_rejected(tmp_path, make_symlink):
    app_root = tmp_path / "app"
    installed_files(app_root, ["cache/pip/package.whl"])
    root_link = tmp_path / "linked-app"
    make_symlink(root_link, app_root)
    with pytest.raises(ValueError):
        module_cleaner.delete_candidates(root_link)


@pytest.mark.parametrize("component", ["file", "parent", "app_root"])
def test_windows_reparse_attribute_is_rejected(tmp_path, monkeypatch, component):
    app_root = tmp_path / "app"
    [path] = installed_files(app_root, ["cache/pip/package.whl"])
    original = Path.lstat
    target = {"file": path, "parent": path.parent, "app_root": app_root}[component]

    def reparse_lstat(self, *args, **kwargs):
        if self == target:
            return SimpleNamespace(
                st_mode=stat.S_IFREG if component == "file" else stat.S_IFDIR,
                st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT,
            )
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "lstat", reparse_lstat)
    if component == "app_root":
        with pytest.raises(ValueError):
            module_cleaner.delete_candidates(app_root)
    else:
        assert module_cleaner.delete_candidates(app_root) == []
    assert path.exists()


def test_cancel_and_changed_file_after_confirmation_are_preserved(
    tmp_path, monkeypatch
):
    app_root = tmp_path / "app"
    [path] = installed_files(app_root, ["cache/pip/package.whl"])
    monkeypatch.setattr("builtins.input", lambda _: "CANCEL")
    assert module_cleaner.clean(app_root, yes=False) == 1
    assert path.exists()

    def change_file(_):
        path.write_text("modified after preview")
        return "DELETE"

    monkeypatch.setattr("builtins.input", change_file)
    assert module_cleaner.clean(app_root, yes=False) == 1
    assert path.read_text() == "modified after preview"


def test_changed_records_after_confirmation_stop_cleanup(tmp_path, monkeypatch):
    app_root = tmp_path / "app"
    [path] = installed_files(app_root, ["cache/pip/package.whl"])

    def change_record(_):
        (app_root / "install_records/install_diff.json").write_text("[]")
        return "DELETE"

    monkeypatch.setattr("builtins.input", change_record)
    assert module_cleaner.clean(app_root, yes=False) == 1
    assert path.exists()


def test_report_links_cannot_write_outside_app(tmp_path, make_symlink):
    app_root = tmp_path / "app"
    [path] = installed_files(app_root, ["cache/pip/package.whl"])
    outside = tmp_path / "outside"
    outside.write_text("keep")
    report = app_root / "install_records/cleaner_report.json"
    make_symlink(report, outside)
    with pytest.raises(ValueError):
        module_cleaner.dry_run(app_root)
    assert path.exists() and outside.read_text() == "keep"


def test_log_links_cannot_write_outside_app(tmp_path, make_symlink):
    app_root = tmp_path / "app"
    [path] = installed_files(app_root, ["cache/pip/package.whl"])
    outside = tmp_path / "outside"
    outside.write_text("keep")
    make_symlink(app_root / "logs", tmp_path)
    assert module_cleaner.clean(app_root, yes=True) == 1
    assert path.exists() and outside.read_text() == "keep"


@pytest.mark.parametrize("component", ["report", "logs"])
def test_report_and_log_reparse_attributes_are_rejected(tmp_path, monkeypatch, component):
    app_root = tmp_path / "app"
    [path] = installed_files(app_root, ["cache/pip/package.whl"])
    target = app_root / ("install_records/cleaner_report.json" if component == "report" else "logs")
    if component == "report":
        target.write_text("keep")
    else:
        target.mkdir()
    original = Path.lstat

    def reparse_lstat(self, *args, **kwargs):
        if self == target:
            return SimpleNamespace(
                st_mode=stat.S_IFDIR if component == "logs" else stat.S_IFREG,
                st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT,
            )
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "lstat", reparse_lstat)
    if component == "report":
        with pytest.raises(ValueError):
            module_cleaner.dry_run(app_root)
        assert target.read_text() == "keep"
    else:
        assert module_cleaner.clean(app_root, yes=True) == 1
        assert list(target.iterdir()) == []
    assert path.exists()
