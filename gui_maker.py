"""GUI表示を担当するモジュールです。"""
#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

import os
import tkinter as tk
from collections.abc import Callable, Iterable
from pathlib import Path
from tkinter import filedialog, messagebox

import converters.document_converter as document_converter_rules
import dictionaries.hi_security_dict as hi_security_rules
import file_checker as file_checker_rules
from config import default_open_folder
from text_editor.main import run_text_editor


def run_gui(convert_file: Callable[[str | Path, str | Path, str, bool], None]) -> None:
    """選択したファイルを順番にWordPress Gutenberg向けHTMLへ変換します。"""
    root = tk.Tk()
    root.withdraw()
    try:
        mode, repair_mode = _select_mode_with_gui(root)
        if not mode:
            return

        load_file_paths: list[str] = []
        save_directory: Path | None = None
        while True:
            if not load_file_paths:
                load_file_paths = list(filedialog.askopenfilenames(
                    title="変換するファイルを選んでください（複数選択可）",
                    filetypes=file_checker_rules.SUPPORTED_FILE_TYPES,
                    parent=root,
                    initialdir=default_open_folder(),
                ))
                if not load_file_paths:
                    return
                save_directory = None

            load_file_path = load_file_paths.pop(0)
            if Path(load_file_path).suffix.lower() in document_converter_rules.DOCUMENT_EXTENSIONS or (
                Path(load_file_path).suffix.lower() == ".txt" and _should_open_text_editor(root)
            ):
                # 編集画面は別のTkウインドウを使うため、選択画面を閉じてから開く。
                root.destroy()
                try:
                    run_text_editor(load_file_path)
                finally:
                    root = tk.Tk()
                    root.withdraw()
                if not load_file_paths:
                    return
                continue

            default_save_file_path = create_default_save_file_path(
                load_file_path, repair_mode=repair_mode
            )
            if save_directory is None:
                selection = show_save_destination_dialog(
                    root, default_save_file_path, load_file_path
                )
                if selection is None:
                    return
                save_file_path, save_all_in_folder = selection
                if save_all_in_folder:
                    save_directory = save_file_path.parent
            else:
                save_file_path = create_available_save_file_path(
                    save_directory / default_save_file_path.name,
                    protected_paths=[load_file_path, *load_file_paths],
                )

            if save_file_path.resolve() == Path(load_file_path).resolve():
                messagebox.showerror("保存先エラー", "変換元ファイルは上書きできません。", parent=root)
                return

            try:
                convert_file(load_file_path, save_file_path, mode, repair_mode)
            except (ValueError, TypeError, OSError) as error:
                messagebox.showerror("変換エラー", str(error), parent=root)
                return

            if show_conversion_complete_dialog(root, save_file_path) != "next":
                return
    finally:
        root.destroy()


def show_save_destination_dialog(
    root: tk.Tk, default_save_file_path: Path, load_file_path: str | Path
) -> tuple[Path, bool] | None:
    """保存先と、残りの選択ファイルを同じフォルダへ保存するかを確認します。"""
    result: tuple[Path, bool] | None = None
    path_value = tk.StringVar(value=str(default_save_file_path))
    save_all_value = tk.BooleanVar(value=False)
    dialog = tk.Toplevel(root)
    dialog.title("変換後HTMLの保存先")
    dialog.resizable(False, False)
    dialog.grab_set()

    tk.Label(dialog, text="保存ファイル名:").pack(padx=20, pady=(16, 4), anchor="w")
    path_frame = tk.Frame(dialog)
    path_frame.pack(padx=20, fill="x")
    tk.Entry(path_frame, textvariable=path_value, width=65).pack(side="left", fill="x", expand=True)

    def browse_save_file() -> None:
        current_path = Path(path_value.get()).expanduser()
        save_file_path = filedialog.asksaveasfilename(
            title="変換後HTMLの保存先を選んでください",
            defaultextension=".wp_html",
            initialfile=current_path.name,
            initialdir=str(current_path.parent),
            filetypes=[("WordPress HTML", "*.wp_html"), ("HTML", "*.html"), ("すべてのファイル", "*.*")],
            parent=dialog,
        )
        if save_file_path:
            path_value.set(save_file_path)

    tk.Button(path_frame, text="参照...", command=browse_save_file).pack(side="left", padx=(8, 0))
    tk.Checkbutton(
        dialog,
        text="全てのファイルをこのフォルダに保存する",
        variable=save_all_value,
    ).pack(padx=20, pady=(12, 4), anchor="w")

    def decide_save_file() -> None:
        nonlocal result
        if not path_value.get().strip():
            messagebox.showerror("保存先エラー", "保存ファイル名を入力してください。", parent=dialog)
            return
        save_file_path = Path(path_value.get().strip()).expanduser()
        if not save_file_path.suffix:
            save_file_path = save_file_path.with_suffix(".wp_html")
        if not save_file_path.parent.is_dir() or save_file_path.is_dir():
            messagebox.showerror("保存先エラー", "保存先フォルダを確認してください。", parent=dialog)
            return
        if save_file_path.resolve() == Path(load_file_path).resolve():
            messagebox.showerror("保存先エラー", "変換元ファイルは上書きできません。", parent=dialog)
            return
        if save_file_path.exists() and not messagebox.askyesno(
            "上書き確認", f"既存ファイルを上書きしますか？\n{save_file_path}", parent=dialog
        ):
            return
        result = (save_file_path, save_all_value.get())
        dialog.destroy()

    button_frame = tk.Frame(dialog)
    button_frame.pack(padx=20, pady=(8, 16), anchor="e")
    tk.Button(button_frame, text="キャンセル", command=dialog.destroy).pack(side="left", padx=(0, 8))
    tk.Button(button_frame, text="保存して変換", command=decide_save_file).pack(side="left")

    dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
    root.wait_window(dialog)
    return result


def create_available_save_file_path(
    save_file_path: Path, protected_paths: Iterable[str | Path] = ()
) -> Path:
    """既存ファイルや変換待ちの入力ファイルと重ならない保存名を返します。"""
    protected = {Path(path).resolve() for path in protected_paths}
    candidate = save_file_path
    number = 2
    while candidate.exists() or candidate.resolve() in protected:
        candidate = save_file_path.with_name(
            f"{save_file_path.stem}_{number}{save_file_path.suffix}"
        )
        number += 1
    return candidate


def create_default_save_file_path(load_file_path: str | Path, repair_mode: bool = False) -> Path:
    """変換後HTMLの標準保存先を作ります。"""
    load_file_path = Path(load_file_path)
    suffix = "repair" if repair_mode else "wordpress"
    return load_file_path.with_name(f"{load_file_path.stem}_{suffix}.wp_html")


def show_conversion_complete_dialog(root: tk.Tk, save_file_path: str | Path) -> str:
    """変換完了後、次のファイルに進むか終了するかを選びます。"""
    save_file_path = Path(save_file_path)
    result = "exit"
    dialog = tk.Toplevel(root)
    dialog.title("変換完了")
    dialog.resizable(False, False)
    dialog.grab_set()

    tk.Label(
        dialog,
        text=f"変換が完了しました。\n\n{save_file_path}",
        justify="left",
        anchor="w",
    ).pack(padx=20, pady=(16, 12), fill="x")

    button_frame = tk.Frame(dialog)
    button_frame.pack(padx=20, pady=(0, 16), anchor="e")

    def open_save_folder() -> None:
        try:
            os.startfile(save_file_path.parent)
        except OSError as error:
            messagebox.showerror("フォルダを開けません", str(error), parent=dialog)

    def convert_next_file() -> None:
        nonlocal result
        result = "next"
        dialog.destroy()

    tk.Button(
        button_frame,
        text="フォルダを開く",
        command=open_save_folder,
    ).pack(side="left", padx=(0, 8))
    tk.Button(
        button_frame, text="次のファイルを変換する", command=convert_next_file
    ).pack(side="left", padx=(0, 8))
    tk.Button(button_frame, text="終了", command=dialog.destroy).pack(side="left")

    dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
    root.wait_window(dialog)
    return result


def _select_mode_with_gui(root: tk.Tk) -> tuple[str, bool]:
    """GUIで変換モードを選びます。"""
    selected_mode = tk.StringVar(value=hi_security_rules.NORMAL_MODE)
    selected_repair_mode = tk.BooleanVar(value=False)
    result: dict[str, str | bool] = {"mode": "", "repair_mode": False}

    mode_window = tk.Toplevel(root)
    mode_window.title("変換モード")
    mode_window.resizable(False, False)
    mode_window.grab_set()

    tk.Checkbutton(
        mode_window,
        text="修復モード（既存のWordPressコードを直す）",
        variable=selected_repair_mode,
    ).pack(padx=20, pady=(16, 8), anchor="w")

    tk.Label(mode_window, text="適用するモードを選んでください").pack(
        padx=20,
        pady=(0, 8),
        anchor="w",
    )
    tk.Radiobutton(
        mode_window,
        text="Normal",
        variable=selected_mode,
        value=hi_security_rules.NORMAL_MODE,
    ).pack(padx=24, anchor="w")
    tk.Radiobutton(
        mode_window,
        text="Middle / 事業所WP向け",
        variable=selected_mode,
        value=hi_security_rules.MIDDLE_MODE,
    ).pack(padx=24, anchor="w")
    tk.Radiobutton(
        mode_window,
        text="High-Security",
        variable=selected_mode,
        value=hi_security_rules.HIGH_SECURITY_MODE,
    ).pack(padx=24, anchor="w")

    def decide_mode() -> None:
        result["mode"] = selected_mode.get()
        result["repair_mode"] = selected_repair_mode.get()
        mode_window.destroy()

    tk.Button(mode_window, text="OK", command=decide_mode).pack(pady=(8, 16))
    mode_window.protocol("WM_DELETE_WINDOW", mode_window.destroy)
    root.wait_window(mode_window)
    return str(result["mode"]), bool(result["repair_mode"])


def _should_open_text_editor(root: tk.Tk) -> bool:
    """通常の.txtをtext_editorで開くか確認します。"""
    return messagebox.askyesno(
        "text_editorで開きますか？",
        "通常の .txt ファイルです。\n\n"
        "見出しやリストなどをMarkdown記法で整えるため、text_editorで開きますか？\n\n"
        "編集後は元の .txt を残し、Markdown（.md）として保存できます。\n\n"
        "「いいえ」を選ぶと、従来通り通常段落として変換します。",
        parent=root,
    )
