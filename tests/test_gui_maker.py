"""GUI補助関数のテストです。"""
#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from typing import cast

from gui_maker import (
    _should_open_text_editor,
    create_available_save_file_path,
    create_default_save_file_path,
    run_gui,
    show_conversion_complete_dialog,
    show_save_destination_dialog,
)


def test_create_default_save_file_path_uses_wp_html_extension() -> None:
    """標準保存先の拡張子が.wp_htmlになるテストです。"""
    load_file_path = Path("sample.md")

    save_file_path = create_default_save_file_path(load_file_path)

    assert save_file_path.name == "sample_wordpress.wp_html"


def test_create_default_save_file_path_uses_repair_suffix() -> None:
    """修復モードの標準保存先はrepair名になるテストです。"""
    load_file_path = Path("sample.wp_html")

    save_file_path = create_default_save_file_path(load_file_path, repair_mode=True)

    assert save_file_path.name == "sample_repair.wp_html"


def test_txt_editor_prompt_explains_markdown_save(monkeypatch) -> None:
    captured: dict[str, str] = {}

    def fake_askyesno(title: str, message: str, **_kwargs) -> bool:
        captured["title"] = title
        captured["message"] = message
        return True

    monkeypatch.setattr("gui_maker.messagebox.askyesno", fake_askyesno)

    root = cast(tk.Tk, object())
    assert _should_open_text_editor(root)
    assert "Markdown記法" in captured["message"]
    assert "Markdown（.md）として保存" in captured["message"]


class FakeRoot:
    def __init__(self) -> None:
        self.destroyed = False
        self.on_wait: Callable[[], None] = lambda: None

    def withdraw(self) -> None:
        pass

    def destroy(self) -> None:
        self.destroyed = True

    def wait_window(self, _dialog) -> None:
        self.on_wait()


def test_open_picker_receives_configured_folder(monkeypatch, tmp_path) -> None:
    captured = {}
    monkeypatch.setattr("gui_maker.tk.Tk", FakeRoot)
    monkeypatch.setattr("gui_maker._select_mode_with_gui", lambda _root: ("normal", False))
    monkeypatch.setattr("gui_maker.default_open_folder", lambda: str(tmp_path))

    def choose(**kwargs):
        captured.update(kwargs)
        return ()

    monkeypatch.setattr("gui_maker.filedialog.askopenfilenames", choose)
    run_gui(lambda *_args: None)
    assert captured["initialdir"] == str(tmp_path)


def test_selected_files_wait_for_next_and_share_save_folder(monkeypatch, tmp_path) -> None:
    first = tmp_path / "first.md"
    second = tmp_path / "second.md"
    first.write_text("first", encoding="utf-8")
    second.write_text("second", encoding="utf-8")
    existing = tmp_path / "second_wordpress.wp_html"
    existing.write_text("keep", encoding="utf-8")
    roots: list[FakeRoot] = []
    selections: list[tuple[Path, Path]] = []
    completed: list[Path] = []

    def fake_root() -> FakeRoot:
        root = FakeRoot()
        roots.append(root)
        return root

    monkeypatch.setattr("gui_maker.tk.Tk", fake_root)
    monkeypatch.setattr("gui_maker._select_mode_with_gui", lambda _root: ("normal", False))
    monkeypatch.setattr(
        "gui_maker.filedialog.askopenfilenames",
        lambda **_kwargs: (str(first), str(second)),
    )

    def choose_save_file(_root, default_save_file_path, load_file_path):
        selections.append((default_save_file_path, Path(load_file_path)))
        return tmp_path / "custom.wp_html", True

    monkeypatch.setattr("gui_maker.show_save_destination_dialog", choose_save_file)

    def complete(_root, save_file_path):
        completed.append(Path(save_file_path))
        return "next" if len(completed) == 1 else "exit"

    monkeypatch.setattr("gui_maker.show_conversion_complete_dialog", complete)

    def convert(load_file_path, save_file_path, _mode, _repair_mode):
        Path(save_file_path).write_text(Path(load_file_path).read_text(encoding="utf-8"), encoding="utf-8")

    run_gui(convert)

    assert len(selections) == 1
    assert selections[0][1] == first
    assert completed == [tmp_path / "custom.wp_html", tmp_path / "second_wordpress_2.wp_html"]
    assert completed[1].read_text(encoding="utf-8") == "second"
    assert existing.read_text(encoding="utf-8") == "keep"
    assert roots[0].destroyed


def test_next_after_last_file_opens_file_picker_again(monkeypatch, tmp_path) -> None:
    first = tmp_path / "first.md"
    second = tmp_path / "second.md"
    selected = iter([(str(first),), (str(second),)])
    saved: list[Path] = []
    monkeypatch.setattr("gui_maker.tk.Tk", FakeRoot)
    monkeypatch.setattr("gui_maker._select_mode_with_gui", lambda _root: ("normal", False))
    monkeypatch.setattr("gui_maker.filedialog.askopenfilenames", lambda **_kwargs: next(selected))

    def choose_save_file(_root, default_save_file_path, _load_file_path):
        saved.append(default_save_file_path)
        return default_save_file_path, False

    monkeypatch.setattr("gui_maker.show_save_destination_dialog", choose_save_file)
    finished: list[Path] = []

    def complete(_root, save_file_path):
        finished.append(Path(save_file_path))
        return "next" if len(finished) == 1 else "exit"

    monkeypatch.setattr("gui_maker.show_conversion_complete_dialog", complete)
    run_gui(lambda *_args: None)
    assert saved == [tmp_path / "first_wordpress.wp_html", tmp_path / "second_wordpress.wp_html"]


def test_available_save_path_avoids_existing_and_selected_input(tmp_path) -> None:
    save_file_path = tmp_path / "article_wordpress.wp_html"
    (tmp_path / "article_wordpress_2.wp_html").write_text("keep", encoding="utf-8")
    assert create_available_save_file_path(save_file_path, [save_file_path]) == (
        tmp_path / "article_wordpress_3.wp_html"
    )


def test_save_dialog_has_save_all_checkbox_and_returns_choice(monkeypatch, tmp_path) -> None:
    root = FakeRoot()
    buttons: dict[str, Callable[[], None]] = {}
    checkboxes: list[str] = []

    class FakeVariable:
        def __init__(self, value=None) -> None:
            self.value = value

        def get(self):
            return self.value

        def set(self, value) -> None:
            self.value = value

    class FakeWidget:
        def __init__(self, _parent=None, **kwargs) -> None:
            if "command" in kwargs:
                buttons[kwargs["text"]] = kwargs["command"]
            if "variable" in kwargs and "text" in kwargs:
                checkboxes.append(kwargs["text"])
                kwargs["variable"].set(True)

        def pack(self, **_kwargs) -> None:
            pass

        def title(self, _title) -> None:
            pass

        def resizable(self, *_args) -> None:
            pass

        def grab_set(self) -> None:
            pass

        def protocol(self, *_args) -> None:
            pass

        def destroy(self) -> None:
            pass

    for name in ("Toplevel", "Label", "Frame", "Entry", "Button", "Checkbutton"):
        monkeypatch.setattr(f"gui_maker.tk.{name}", FakeWidget)
    monkeypatch.setattr("gui_maker.tk.StringVar", FakeVariable)
    monkeypatch.setattr("gui_maker.tk.BooleanVar", FakeVariable)
    root.on_wait = lambda: buttons["保存して変換"]()

    save_file_path = tmp_path / "article_wordpress.wp_html"
    assert show_save_destination_dialog(cast(tk.Tk, root), save_file_path, tmp_path / "article.md") == (
        save_file_path,
        True,
    )
    assert checkboxes == ["全てのファイルをこのフォルダに保存する"]


def test_completion_dialog_next_and_exit_buttons(monkeypatch, tmp_path) -> None:
    buttons: dict[str, Callable[[], None]] = {}

    class FakeWidget:
        def __init__(self, _parent=None, **kwargs) -> None:
            if "command" in kwargs:
                buttons[kwargs["text"]] = kwargs["command"]

        def pack(self, **_kwargs) -> None:
            pass

        def title(self, _title) -> None:
            pass

        def resizable(self, *_args) -> None:
            pass

        def grab_set(self) -> None:
            pass

        def protocol(self, *_args) -> None:
            pass

        def destroy(self) -> None:
            pass

    for name in ("Toplevel", "Label", "Frame", "Button"):
        monkeypatch.setattr(f"gui_maker.tk.{name}", FakeWidget)
    root = FakeRoot()
    root.on_wait = lambda: buttons["次のファイルを変換する"]()
    assert show_conversion_complete_dialog(cast(tk.Tk, root), tmp_path / "article.wp_html") == "next"
    assert set(buttons) == {"フォルダを開く", "次のファイルを変換する", "終了"}

    root.on_wait = lambda: buttons["終了"]()
    assert show_conversion_complete_dialog(cast(tk.Tk, root), tmp_path / "article.wp_html") == "exit"
