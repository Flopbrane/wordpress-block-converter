from types import SimpleNamespace
from typing import cast

import pytest

import storage
from dictionaries import rule_loader
from main import convert_file


def test_conversion_cannot_overwrite_source_or_hardlink_alias(tmp_path):
    source = tmp_path / "sample.md"
    source.write_text("original")
    for repair in (False, True):
        with pytest.raises(ValueError):
            convert_file(source, source, repair_mode=repair)
    alias = tmp_path / "alias.wp_html"
    alias.hardlink_to(source)
    with pytest.raises(ValueError):
        convert_file(source, alias)
    assert source.read_text() == "original"


def test_atomic_save_failure_keeps_target_and_removes_temporary_file(
    tmp_path, monkeypatch
):
    target = tmp_path / "result.wp_html"
    target.write_text("keep")

    def fail(*args, **kwargs):
        raise OSError("simulated save failure")

    for operation in ("replace", "fsync"):
        with monkeypatch.context() as context:
            context.setattr(storage.os, operation, fail)
            with pytest.raises(OSError):
                storage.write_save_file(target, "new content")
        assert target.read_text() == "keep"
        assert not list(tmp_path.glob(".wpconv-*.tmp"))


def test_atomic_save_preserves_newlines(tmp_path):
    target = tmp_path / "result.wp_html"
    storage.write_save_file(target, "a\r\nb\n")
    assert target.read_bytes() == b"a\r\nb\n"


def test_atomic_save_rejects_target_symlinks(tmp_path, make_symlink):
    target = tmp_path / "result.wp_html"
    target.write_bytes(b"original")
    link = tmp_path / "linked.wp_html"
    make_symlink(link, target)
    with pytest.raises(ValueError):
        storage.write_save_file(link, "change")
    assert target.read_bytes() == b"original"


def test_atomic_save_rejects_target_hardlinks(tmp_path):
    target = tmp_path / "result.wp_html"
    target.write_bytes(b"original")
    link = tmp_path / "linked.wp_html"
    link.hardlink_to(target)
    with pytest.raises(ValueError):
        storage.write_save_file(link, "change")
    assert target.read_bytes() == b"original"


def test_atomic_save_rejects_reparse_attribute(tmp_path, monkeypatch):
    from pathlib import Path

    target = tmp_path / "result.wp_html"
    target.write_bytes(b"original")
    original = Path.lstat

    def reparse_lstat(self, *args, **kwargs):
        info = original(self, *args, **kwargs)
        if self == target:
            return SimpleNamespace(
                st_mode=info.st_mode,
                st_nlink=info.st_nlink,
                st_file_attributes=storage.stat.FILE_ATTRIBUTE_REPARSE_POINT,
            )
        return info

    monkeypatch.setattr(Path, "lstat", reparse_lstat)
    with pytest.raises(ValueError):
        storage.write_save_file(target, "change")
    assert target.read_bytes() == b"original"
    assert not list(tmp_path.glob(".wpconv-*.tmp"))


def test_text_input_is_bounded_for_file_and_editor(tmp_path, monkeypatch):
    from text_editor.editor_frame import convert_editor_text_to_gutenberg

    source = tmp_path / "sample.md"
    source.write_text("sample")
    monkeypatch.setattr(storage, "MAX_TEXT_BYTES", 3)
    with pytest.raises(ValueError):
        storage.read_load_file(source)
    with pytest.raises(ValueError):
        convert_editor_text_to_gutenberg("sample", source)


def test_dictionary_size_structure_and_numbers_are_bounded(tmp_path, monkeypatch):
    for index, content in enumerate(
        ("[" * 66 + "0" + "]" * 66, '{"value":NaN}', '{"a":1,"a":2}')
    ):
        source = tmp_path / f"dict-{index}.json"
        source.write_text(content)
        with pytest.raises(ValueError):
            rule_loader.load_json_path(source)
    source = tmp_path / "large.json"
    source.write_text('{"sample":"value"}')
    monkeypatch.setattr(rule_loader, "MAX_DICTIONARY_BYTES", 4)
    with pytest.raises(ValueError):
        rule_loader.load_json_path(source)


@pytest.mark.parametrize(
    "name",
    ["../outside.json", "C:/outside.json", "C:outside.json", "C:\\outside.json",
     "/outside.json", "//server/share/outside.json", "\\outside.json", "x\x00.json"],
)
def test_dictionary_rejects_paths_outside_its_folder(name):
    with pytest.raises(ValueError):
        rule_loader.dictionary_path(name)


def test_dictionary_accepts_relative_subfolder():
    assert rule_loader.dictionary_path(rule_loader.STANDARD_RULES).is_file()


def test_dictionary_references_and_regex_length_are_bounded():
    with pytest.raises(ValueError):
        rule_loader.get_rule("section", "name", tuple("item" for _ in range(66)))
    with pytest.raises(ValueError):
        rule_loader._decode({"$type": "regex", "pattern": "a" * 8193}, ())


def test_template_expansion_is_bounded_before_formatting(monkeypatch):
    monkeypatch.setattr(
        rule_loader, "load_json", lambda _: {"section": {"name": "{word}{word}"}}
    )
    monkeypatch.setattr(rule_loader, "MAX_TEMPLATE_RESULT", 5)
    with pytest.raises(ValueError):
        rule_loader.render_template("section", "name", word="sample")


def test_editor_export_cannot_replace_its_source(tmp_path, monkeypatch):
    from text_editor.editor_frame import TextEditorFrame

    source = tmp_path / "sample.prewp_txt"
    source.write_text("original")
    errors = []
    editor = SimpleNamespace(
        current_file_path=source,
        _is_markdown_mode=lambda: False,
        text_area=SimpleNamespace(get=lambda *args: "new body"),
        _run_lint=lambda value: [],
        _create_default_wordpress_save_file_path=lambda: source.with_suffix(".wp_html"),
        winfo_toplevel=lambda: None,
    )
    monkeypatch.setattr(
        "text_editor.editor_frame.filedialog.asksaveasfilename",
        lambda **kwargs: str(source),
    )
    monkeypatch.setattr(
        "text_editor.editor_frame.messagebox.showerror",
        lambda *args, **kwargs: errors.append(args),
    )
    assert not TextEditorFrame.convert_to_wordpress_html(cast(TextEditorFrame, editor))
    assert errors and source.read_text() == "original"


def test_markdown_reload_over_limit_reports_error_and_keeps_saved_source(
    tmp_path, monkeypatch
):
    from text_editor.editor_frame import TextEditorFrame

    source = tmp_path / "saved.md"
    output = tmp_path / "result.wp_html"
    output.write_text("existing output", encoding="utf-8")
    errors = []
    dialogs = []

    def save_source(*, show_completion):
        assert not show_completion
        source.write_text("saved draft", encoding="utf-8")
        return True

    editor = SimpleNamespace(
        current_file_path=source,
        _is_markdown_mode=lambda: True,
        save_as_markdown=save_source,
        winfo_toplevel=lambda: None,
    )
    monkeypatch.setattr(storage, "MAX_TEXT_BYTES", 3)
    monkeypatch.setattr(
        "text_editor.editor_frame.messagebox.showerror",
        lambda *args, **kwargs: errors.append(args),
    )
    monkeypatch.setattr(
        "text_editor.editor_frame.filedialog.asksaveasfilename",
        lambda **kwargs: dialogs.append(kwargs),
    )
    assert not TextEditorFrame.convert_to_wordpress_html(cast(TextEditorFrame, editor))
    assert errors and "上限" in errors[0][1] and "保存" in errors[0][1]
    assert not dialogs
    assert source.read_text(encoding="utf-8") == "saved draft"
    assert output.read_text(encoding="utf-8") == "existing output"


@pytest.mark.parametrize(
    "read_error",
    [OSError("read failed"), UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid")],
)
def test_markdown_reload_io_error_shows_saved_path_and_stops(
    tmp_path, monkeypatch, read_error
):
    from text_editor.editor_frame import TextEditorFrame

    source = tmp_path / "saved.md"
    errors = []
    dialogs = []

    def save_source(*, show_completion):
        source.write_text("saved draft", encoding="utf-8")
        return True

    def fail_read(_):
        raise read_error

    editor = SimpleNamespace(
        current_file_path=source,
        _is_markdown_mode=lambda: True,
        save_as_markdown=save_source,
        winfo_toplevel=lambda: None,
    )
    monkeypatch.setattr("text_editor.editor_frame.read_load_file", fail_read)
    monkeypatch.setattr(
        "text_editor.editor_frame.messagebox.showerror",
        lambda *args, **kwargs: errors.append(args),
    )
    monkeypatch.setattr(
        "text_editor.editor_frame.filedialog.asksaveasfilename",
        lambda **kwargs: dialogs.append(kwargs),
    )
    assert not TextEditorFrame.convert_to_wordpress_html(cast(TextEditorFrame, editor))
    assert errors and str(source) in errors[0][1] and "保存" in errors[0][1]
    assert not dialogs and source.read_text(encoding="utf-8") == "saved draft"
