# pylint: disable=C0301,W0201
"""平文入力補助エディタの画面本体です。"""
#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import TypedDict, cast

import converters.document_converter as document_converter_rules
import dictionaries.hi_security_dict as hi_security_rules
import dictionaries.markdown_dict as markdown_rules
import dictionaries.wp_txt_dict as wp_txt_rules
from config import default_open_folder
from converters.document_converter import (
    LIBREOFFICE_DOWNLOAD_URL,
    LibreOfficeNotFoundError,
    convert_document_to_markdown,
)
from converters.markdown_converter import convert_markdown_to_gutenberg
from converters.wp_txt_converter import convert_wp_txt_to_gutenberg
from lint import LintIssue as WpHtmlLintIssue
from lint import lint_css, lint_wp_html
from storage import read_load_file, validate_load_data, write_save_file
from text_editor.linter import LintIssue, format_lint_issues, has_errors, lint_prewp_txt
from text_editor.markdown_linter import lint_markdown
from text_editor.marker_menu import MarkerMenu
from text_editor.markers import MARKDOWN_MARKERS, PREWP_MARKERS

AnyLintIssue = LintIssue | WpHtmlLintIssue
MARKDOWN_EDITOR_EXTENSIONS: set[str] = {".txt"} | markdown_rules.MARKDOWN_EXTENSIONS | document_converter_rules.DOCUMENT_EXTENSIONS


class _MessageBoxParentOptions(TypedDict, total=False):
    parent: tk.Misc


def offer_libreoffice_download(parent: tk.Misc | None) -> None:
    """.doc を開くための公式ダウンロード先を案内します。"""
    parent_options: _MessageBoxParentOptions = {"parent": parent} if parent is not None else {}
    open_site = messagebox.askyesno(
        "LibreOfficeが必要です",
        "古い .doc ファイルを開くには、LibreOfficeを別途インストールしてください。\n\n"
        f"公式サイト: {LIBREOFFICE_DOWNLOAD_URL}\n\n"
        "インストール後に、もう一度 .doc ファイルを開いてください。\n"
        "または、先に .docx 形式で保存し直してください。\n\n"
        "公式サイトをブラウザーで開きますか？",
        **parent_options,
    )
    if open_site:
        try:
            opened = webbrowser.open(LIBREOFFICE_DOWNLOAD_URL)
        except (OSError, webbrowser.Error):
            opened = False
        if not opened:
            messagebox.showwarning(
                "公式サイトを開けませんでした",
                f"ブラウザーで次のURLを開いてください。\n{LIBREOFFICE_DOWNLOAD_URL}",
                **parent_options,
            )


def is_markdown_editor_path(load_file_path: str | Path | None) -> bool:
    """新規・平文・MarkdownをMarkdown編集経路として判定します。"""
    if load_file_path is None:
        return True
    return Path(load_file_path).suffix.lower() in MARKDOWN_EDITOR_EXTENSIONS


def create_default_markdown_save_file_path(load_file_path: str | Path | None) -> Path:
    """元の.txtを残したまま保存する.mdパスを作ります。"""
    if load_file_path is None:
        return Path.cwd() / "article.md"
    return Path(load_file_path).with_suffix(".md")


def convert_editor_text_to_gutenberg(
    load_file: str,
    load_file_path: str | Path | None,
) -> str:
    """編集形式に対応するconverterでWordPress HTMLへ変換します。"""
    validate_load_data(load_file)
    if is_markdown_editor_path(load_file_path):
        return convert_markdown_to_gutenberg(load_file)
    return convert_wp_txt_to_gutenberg(load_file)


class TextEditorFrame(tk.Frame):
    """Markdownと既存prewp_txtを編集する簡易エディタです。"""

    def __init__(self, master: tk.Misc, load_file_path: str | Path | None = None) -> None:
        super().__init__(master)
        self.current_file_path: Path | None = None
        self._lint_tooltip: tk.Toplevel | None = None
        self._lint_tooltip_after_id: str | None = None
        self._lint_mode_var = tk.StringVar(value=hi_security_rules.NORMAL_MODE)
        self.pack(fill="both", expand=True)
        self._create_widgets()
        self._create_menu()
        self._refresh_editor_mode()
        if load_file_path:
            self.open_file(load_file_path)

    def _create_widgets(self) -> None:
        toolbar = tk.Frame(self)
        toolbar.pack(side="top", fill="x")
        tk.Button(toolbar, text="文法チェック", command=self.run_lint_check).pack(
            side="left",
            padx=6,
            pady=4,
        )
        tk.Label(toolbar, text="チェックモード").pack(side="left", padx=(6, 2))
        tk.OptionMenu(toolbar, self._lint_mode_var, *hi_security_rules.DISPLAY_CONVERSION_MODES).pack(
            side="left",
            padx=(0, 8),
            pady=4,
        )
        self.editor_mode_label = tk.Label(toolbar, text="", anchor="w")
        self.editor_mode_label.pack(side="left", padx=(0, 8))
        self.lint_status_label = tk.Label(
            toolbar,
            text="文法チェック: 未実行",
            anchor="w",
        )
        self.lint_status_label.pack(side="left", fill="x", expand=True, padx=(0, 6))

        editor_pane = tk.Frame(self)
        editor_pane.pack(side="top", fill="both", expand=True)
        self.text_area = tk.Text(editor_pane, wrap="word", undo=True)
        self.text_area.tag_configure("lint_error_line", background="#ffe5e5")
        self.text_area.tag_configure("lint_warning_line", background="#fff6cc")
        scrollbar = tk.Scrollbar(editor_pane, command=self.text_area.yview)
        self.text_area.configure(yscrollcommand=scrollbar.set)
        self.text_area.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        issue_pane = tk.Frame(self)
        issue_pane.pack(side="bottom", fill="x")
        tk.Label(issue_pane, text="文法チェック結果", anchor="w").pack(fill="x")
        self.lint_issue_listbox = tk.Listbox(issue_pane, height=4)
        self.lint_issue_listbox.pack(side="left", fill="x", expand=True)
        issue_scrollbar = tk.Scrollbar(issue_pane, command=self.lint_issue_listbox.yview)
        issue_scrollbar.pack(side="right", fill="y")
        self.lint_issue_listbox.configure(yscrollcommand=issue_scrollbar.set)
        self.lint_issue_listbox.bind("<<ListboxSelect>>", self._jump_to_selected_lint_issue)
        self.lint_issue_listbox.bind("<Motion>", self._show_lint_list_hover)
        self.lint_issue_listbox.bind("<Leave>", self._hide_lint_tooltip)
        self._last_lint_issues: list[AnyLintIssue] = []
        self.marker_menu = MarkerMenu(self.text_area, MARKDOWN_MARKERS)

    def _create_menu(self) -> None:
        root: tk.Tk | tk.Toplevel = self.winfo_toplevel()
        menu_bar = tk.Menu(root)
        file_menu = tk.Menu(menu_bar, tearoff=False)
        file_menu.add_command(label="開く", command=self.ask_open_file)
        file_menu.add_command(label="保存", command=self.save)
        file_menu.add_command(label="名前を付けて保存", command=self.save_as)
        file_menu.add_command(label="Markdownとして保存", command=self.save_as_markdown)
        file_menu.add_command(label=".prewp_txtとして保存", command=self.save_as_prewp_txt)
        file_menu.add_command(label="WordPress HTMLへ変換して保存", command=self.convert_to_wordpress_html)
        file_menu.add_separator()
        file_menu.add_command(label="閉じる", command=root.destroy)
        menu_bar.add_cascade(label="ファイル", menu=file_menu)
        tool_menu = tk.Menu(menu_bar, tearoff=False)
        tool_menu.add_command(label="文法チェック", command=self.run_lint_check)
        menu_bar.add_cascade(label="ツール", menu=tool_menu)
        root.configure(menu=menu_bar)

    def ask_open_file(self) -> None:
        """開くファイルを選択します。"""
        load_file_path: str = filedialog.askopenfilename(
            initialdir=default_open_folder(),
            title="開くファイルを選んでください",
            filetypes=[
                ("編集対象", "*.txt *.md *.markdown *.rtf *.doc *.docx *.prewp_txt *.wp_txt *.wptxt *.wp_html *.html *.htm *.css"),
                ("Markdown", "*.md *.markdown"),
                ("文書", "*.rtf *.doc *.docx"),
                ("テキスト", "*.txt *.prewp_txt *.wp_txt *.wptxt"),
                ("WordPress HTML", "*.wp_html *.html *.htm"),
                ("CSS", "*.css"),
                ("すべてのファイル", "*.*"),
            ],
        )
        if load_file_path:
            self.open_file(load_file_path)

    def open_file(self, load_file_path: str | Path) -> None:
        """ファイルを読み込んでエディタに表示します。"""
        path = Path(load_file_path)
        try:
            if path.suffix.lower() == ".pdf":
                raise ValueError("PDF 本文の読み込みは今回の対象外です。")
            load_file = (convert_document_to_markdown(path) if path.suffix.lower() in document_converter_rules.DOCUMENT_EXTENSIONS
                         else read_load_file(path))
        except LibreOfficeNotFoundError:
            offer_libreoffice_download(self.winfo_toplevel())
            return
        except (OSError, ValueError, RuntimeError, UnicodeError) as error:
            messagebox.showerror("読み込みエラー", str(error), parent=self.winfo_toplevel())
            return
        self.current_file_path = path
        self.text_area.delete("1.0", "end")
        self.text_area.insert("1.0", load_file)
        self._clear_lint_marks()
        self._refresh_editor_mode()
        if path.suffix.lower() in document_converter_rules.DOCUMENT_EXTENSIONS:
            self.editor_mode_label.configure(text="編集形式: Markdown（文書から抽出・要確認）")
        self.winfo_toplevel().title(f"text_editor - {self.current_file_path}")

    def save(self) -> bool:
        """現在のファイルへ保存します。"""
        if self.current_file_path is None or self.current_file_path.suffix.lower() in ({".txt"} | document_converter_rules.DOCUMENT_EXTENSIONS):
            return self.save_as_markdown()
        return self._save_to_path(self.current_file_path)

    def save_as(self) -> bool:
        """名前を付けて保存します。"""
        if self._is_markdown_mode():
            return self.save_as_markdown()
        save_file_path: str = filedialog.asksaveasfilename(
            title="保存先を選んでください",
            defaultextension=".prewp_txt",
            filetypes=[
                ("prewp_txt", "*.prewp_txt"),
                ("WP-TXT", "*.wp_txt *.wptxt"),
                ("WordPress HTML", "*.wp_html *.html *.htm"),
                ("CSS", "*.css"),
                ("テキスト", "*.txt"),
                ("すべてのファイル", "*.*"),
            ],
        )
        if not save_file_path:
            return False
        return self._save_to_path(Path(save_file_path))

    def save_as_markdown(self, show_completion: bool = True) -> bool:
        """元ファイルを残し、標準の.mdとして保存します。"""
        default_path = create_default_markdown_save_file_path(self.current_file_path)
        save_file_path = filedialog.asksaveasfilename(
            title="Markdownとして保存",
            defaultextension=".md",
            initialfile=default_path.name,
            initialdir=str(default_path.parent),
            filetypes=[
                ("Markdown", "*.md *.markdown"),
                ("すべてのファイル", "*.*"),
            ],
        )
        if not save_file_path:
            return False
        save_path = Path(save_file_path)
        if save_path.suffix.lower() not in markdown_rules.MARKDOWN_EXTENSIONS:
            save_path = save_path.with_suffix(".md")
        return self._save_to_path(save_path, show_completion=show_completion)

    def save_as_prewp_txt(self) -> bool:
        """拡張子を.prewp_txtにして保存します。"""
        initial_file = "article.prewp_txt"
        initial_dir = None
        if self.current_file_path:
            initial_file: str = f"{self.current_file_path.stem}.prewp_txt"
            initial_dir = str(self.current_file_path.parent)

        save_file_path = filedialog.asksaveasfilename(
            title=".prewp_txtとして保存",
            defaultextension=".prewp_txt",
            initialfile=initial_file,
            initialdir=initial_dir,
            filetypes=[("prewp_txt", "*.prewp_txt"), ("すべてのファイル", "*.*")],
        )
        if not save_file_path:
            return False
        return self._save_to_path(Path(save_file_path).with_suffix(".prewp_txt"))

    def _save_to_path(self, save_file_path: Path, show_completion: bool = True) -> bool:
        save_file: str = self.text_area.get("1.0", "end-1c")
        issues: list[AnyLintIssue] = self._run_lint(save_file)
        if issues:
            issue_text = self._format_lint_issues(issues)
            if self._has_errors(issues):
                should_save = messagebox.askyesno(
                    "lintエラーがあります",
                    f"{issue_text}\n\nこのまま保存しますか？",
                    parent=self.winfo_toplevel(),
                )
                if not should_save:
                    return False
            else:
                messagebox.showwarning(
                    "lint警告",
                    issue_text,
                    parent=self.winfo_toplevel(),
                )

        try:
            protected_path = self.current_file_path if self.current_file_path and self.current_file_path.suffix.lower() in ({".txt"} | document_converter_rules.DOCUMENT_EXTENSIONS) else None
            write_save_file(save_file_path, save_file, load_file_path=protected_path)
        except (OSError, ValueError, UnicodeError) as error:
            messagebox.showerror("保存エラー", str(error), parent=self.winfo_toplevel())
            return False
        self.current_file_path = save_file_path
        self._refresh_editor_mode()
        self.winfo_toplevel().title(f"text_editor - {save_file_path}")
        self._set_lint_status(issues)
        if show_completion:
            messagebox.showinfo("保存完了", f"保存しました。\n\n{save_file_path}", parent=self)
        return True

    def convert_to_wordpress_html(self) -> bool:
        """Markdown保存を先に行い、続けてWordPress HTMLへ変換します。"""
        markdown_source_path: Path | None = None
        if self._is_markdown_mode():
            if not self.save_as_markdown(show_completion=False):
                return False
            markdown_source_path = self.current_file_path
            if markdown_source_path is None:
                return False
            try:
                load_file = read_load_file(markdown_source_path)
            except (OSError, ValueError, UnicodeError) as error:
                messagebox.showerror(
                    "Markdown読み込みエラー",
                    f"Markdownは保存されましたが、再読み込みできませんでした。\n\n"
                    f"保存先: {markdown_source_path}\n\n{error}",
                    parent=self.winfo_toplevel(),
                )
                return False
        else:
            load_file = self.text_area.get("1.0", "end-1c")
            issues: list[AnyLintIssue] = self._run_lint(load_file)
            if issues:
                issue_text: str = self._format_lint_issues(issues)
                if self._has_errors(issues):
                    should_convert = messagebox.askyesno(
                        "lintエラーがあります",
                        f"{issue_text}\n\nこのまま変換しますか？",
                        parent=self.winfo_toplevel(),
                    )
                    if not should_convert:
                        return False
                else:
                    messagebox.showwarning("lint警告", issue_text, parent=self.winfo_toplevel())

        default_save_file_path: Path = self._create_default_wordpress_save_file_path()
        save_file_path: str = filedialog.asksaveasfilename(
            title="WordPress HTMLの保存先を選んでください",
            defaultextension=".wp_html",
            initialfile=default_save_file_path.name,
            initialdir=str(default_save_file_path.parent),
            filetypes=[
                ("WordPress HTML", "*.wp_html"),
                ("HTML", "*.html"),
                ("すべてのファイル", "*.*"),
            ],
        )
        if not save_file_path:
            return False

        try:
            save_file = convert_editor_text_to_gutenberg(load_file, self.current_file_path)
            write_save_file(save_file_path, save_file, load_file_path=self.current_file_path)
        except (ValueError, TypeError, OSError) as error:
            messagebox.showerror("変換エラー", str(error), parent=self.winfo_toplevel())
            return False

        if markdown_source_path is not None:
            complete_message = (
                "Markdownを保存し、WordPress HTMLへ変換しました。\n\n"
                f"Markdown:\n{markdown_source_path}\n\n"
                f"WordPress HTML:\n{save_file_path}"
            )
        else:
            complete_message = f"変換しました。\n\n{save_file_path}"
        messagebox.showinfo("変換完了", complete_message, parent=self)
        return True

    def run_lint_check(self) -> None:
        """現在の内容をlintし、問題行をハイライトします。"""
        load_file: str = self.text_area.get("1.0", "end-1c")
        issues = self._run_lint(load_file)
        if not issues:
            messagebox.showinfo(
                "lint結果",
                "lint結果: 問題は見つかりませんでした。",
                parent=self.winfo_toplevel(),
            )
            return

        messagebox.showwarning(
            "lint結果",
            self._format_lint_issues(issues),
            parent=self.winfo_toplevel(),
        )

    def _run_lint(self, load_file: str) -> list[AnyLintIssue]:
        if self._should_use_css_lint():
            issues = cast(list[AnyLintIssue], lint_css(load_file))
        elif self._should_use_wp_html_lint(load_file):
            issues = cast(list[AnyLintIssue], lint_wp_html(load_file, mode=self._lint_mode_var.get()))
        elif self._is_markdown_mode():
            issues = cast(list[AnyLintIssue], lint_markdown(load_file))
        else:
            issues = cast(list[AnyLintIssue], lint_prewp_txt(load_file))
        self._mark_lint_issues(issues)
        return issues

    def _should_use_css_lint(self) -> bool:
        return bool(self.current_file_path and self.current_file_path.suffix.lower() == ".css")

    def _is_markdown_mode(self) -> bool:
        return is_markdown_editor_path(self.current_file_path)

    def _refresh_editor_mode(self) -> None:
        if self._is_markdown_mode():
            self.marker_menu.set_markers(MARKDOWN_MARKERS)
            self.editor_mode_label.configure(text="編集形式: Markdown")
            return
        if self.current_file_path and self.current_file_path.suffix.lower() in wp_txt_rules.WP_TXT_EXTENSIONS:
            self.marker_menu.set_markers(PREWP_MARKERS)
            self.editor_mode_label.configure(text="編集形式: PRE-WP（互換）")
            return
        self.marker_menu.set_markers(PREWP_MARKERS)
        self.editor_mode_label.configure(text="編集形式: 既存形式")

    def _should_use_wp_html_lint(self, load_file: str) -> bool:
        if self.current_file_path and self.current_file_path.suffix.lower() in {
            ".html",
            ".htm",
            ".wp_html",
        }:
            return True
        return "<!-- wp:" in load_file

    def _mark_lint_issues(self, issues: list[AnyLintIssue]) -> None:
        self._clear_lint_marks()
        self._last_lint_issues = issues
        self._refresh_lint_issue_list(issues)
        self._set_lint_status(issues)
        for index, issue in enumerate(issues):
            line_number = self._issue_line_number(issue)
            line_start = f"{line_number}.0"
            line_end = f"{line_number}.end + 1 chars"
            base_tag = "lint_error_line" if self._issue_level(issue) == "error" else "lint_warning_line"
            issue_tag = f"lint_issue_{index}"
            tooltip_text = self._format_single_lint_issue(issue)
            self.text_area.tag_add(base_tag, line_start, line_end)
            self.text_area.tag_add(issue_tag, line_start, line_end)
            self.text_area.tag_bind(
                issue_tag,
                "<Enter>",
                lambda event, text=tooltip_text: self._schedule_lint_tooltip(event, text),
            )
            self.text_area.tag_bind(issue_tag, "<Leave>", self._hide_lint_tooltip)

    def _clear_lint_marks(self) -> None:
        self._hide_lint_tooltip()
        self._last_lint_issues = []
        if hasattr(self, "lint_issue_listbox"):
            self.lint_issue_listbox.delete(0, "end")
        for tag_name in self.text_area.tag_names():
            if tag_name.startswith("lint_issue_") or tag_name in {
                "lint_error_line",
                "lint_warning_line",
            }:
                self.text_area.tag_delete(tag_name)
        self.text_area.tag_configure("lint_error_line", background="#ffe5e5")
        self.text_area.tag_configure("lint_warning_line", background="#fff6cc")
        if hasattr(self, "lint_status_label"):
            self.lint_status_label.configure(text="文法チェック: 未実行")

    def _refresh_lint_issue_list(self, issues: list[AnyLintIssue]) -> None:
        self.lint_issue_listbox.delete(0, "end")
        if not issues:
            self.lint_issue_listbox.insert("end", "問題は見つかりませんでした。")
            return

        for issue in issues:
            label = "エラー" if self._issue_level(issue) == "error" else "警告"
            self.lint_issue_listbox.insert(
                "end",
                f"{self._issue_line_number(issue)}行目 [{label}] {issue.message}",
            )

    def _set_lint_status(self, issues: list[AnyLintIssue]) -> None:
        if not issues:
            self.lint_status_label.configure(text="文法チェック: 問題は見つかりませんでした。")
            return

        error_count = sum(1 for issue in issues if self._issue_level(issue) == "error")
        warning_count = len(issues) - error_count
        self.lint_status_label.configure(
            text=f"文法チェック: エラー {error_count}件 / 警告 {warning_count}件"
        )

    def _jump_to_selected_lint_issue(self, _event: tk.Event) -> None:
        selection = self.lint_issue_listbox.curselection()
        if not selection:
            return

        issue_index = selection[0]
        if issue_index >= len(self._last_lint_issues):
            return

        line_number = self._issue_line_number(self._last_lint_issues[issue_index])
        self.text_area.mark_set("insert", f"{line_number}.0")
        self.text_area.see(f"{line_number}.0")
        self.text_area.focus_set()

    def _show_lint_list_hover(self, event: tk.Event) -> None:
        issue_index = self.lint_issue_listbox.nearest(event.y)
        if issue_index >= len(self._last_lint_issues):
            self._hide_lint_tooltip()
            return

        issue = self._last_lint_issues[issue_index]
        self._schedule_lint_tooltip(event, self._format_single_lint_issue(issue))

    def _schedule_lint_tooltip(self, event: tk.Event, text: str) -> None:
        self._hide_lint_tooltip()
        self._lint_tooltip_after_id = self.after(
            250,
            lambda: self._show_lint_tooltip(event.x_root, event.y_root, text),
        )

    def _show_lint_tooltip(self, x_root: int, y_root: int, text: str) -> None:
        self._lint_tooltip_after_id = None
        tooltip = tk.Toplevel(self)
        tooltip.wm_overrideredirect(True)
        tooltip.wm_geometry(f"+{x_root + 12}+{y_root + 16}")
        label = tk.Label(
            tooltip,
            text=text,
            justify="left",
            background="#fffbe6",
            relief="solid",
            borderwidth=1,
            padx=8,
            pady=5,
            wraplength=520,
        )
        label.pack()
        self._lint_tooltip = tooltip

    def _hide_lint_tooltip(self, _event: tk.Event | None = None) -> None:
        if self._lint_tooltip_after_id is not None:
            self.after_cancel(self._lint_tooltip_after_id)
            self._lint_tooltip_after_id = None
        if self._lint_tooltip is not None:
            self._lint_tooltip.destroy()
            self._lint_tooltip = None

    def _format_lint_issues(self, issues: list[AnyLintIssue]) -> str:
        if not issues:
            return "lint結果: 問題は見つかりませんでした。"
        if all(isinstance(issue, LintIssue) for issue in issues):
            return format_lint_issues([issue for issue in issues if isinstance(issue, LintIssue)])
        return "\n\n".join(self._format_single_lint_issue(issue) for issue in issues)

    def _format_single_lint_issue(self, issue: AnyLintIssue) -> str:
        label = "エラー" if self._issue_level(issue) == "error" else "警告"
        return (
            f"[{label}] {self._issue_line_number(issue)}行目: {issue.message}\n"
            f"  {issue.hint}"
        )

    def _has_errors(self, issues: list[AnyLintIssue]) -> bool:
        prewp_issues = [issue for issue in issues if isinstance(issue, LintIssue)]
        if prewp_issues:
            return has_errors(prewp_issues)
        return any(self._issue_level(issue) == "error" for issue in issues)

    def _issue_line_number(self, issue: AnyLintIssue) -> int:
        if isinstance(issue, WpHtmlLintIssue):
            return issue.line_number
        return issue.line

    def _issue_level(self, issue: AnyLintIssue) -> str:
        if isinstance(issue, WpHtmlLintIssue):
            return issue.level
        return issue.level

    def _create_default_wordpress_save_file_path(self) -> Path:
        if self.current_file_path:
            save_file_name: str = f"{self.current_file_path.stem}_wordpress.wp_html"
            return self.current_file_path.with_name(save_file_name)
        return Path.cwd() / "article_wordpress.wp_html"
