"""メインの駆動ファイルです"""
# pylint: disable=wrong-import-position,wrong-import-order
#########################
# Author: F.Kurokawa
# Description:
#
#########################

from portable_runtime import configure_portable_runtime

configure_portable_runtime()

import argparse
from collections.abc import Callable
from pathlib import Path

import converters.document_converter as document_converter_rules
import dictionaries.hi_security_dict as hi_security_rules
from converters.document_converter import convert_document_to_markdown
from converters.hi_security_filter import apply_hi_security_filter
from converters.safe_output import requires_safe_output, validate_safe_output
from dictionaries.hi_security_dict import normalize_conversion_mode
from file_checker import select_converter
from gui_maker import run_gui
from repair_mode import repair_wordpress_html
from rewrite_style import apply_rewrite_style
from storage import (
    read_load_file,
    validate_conversion_paths,
    validate_load_data,
    write_save_file,
)
from text_editor.main import run_text_editor


def convert_file(
    load_file_path: str | Path,
    save_file_path: str | Path,
    mode: str = hi_security_rules.NORMAL_MODE,
    repair_mode: bool = False,
) -> None:
    """ファイルの拡張子に応じて、WordPress Gutenberg向けHTMLへ変換します。"""
    load_file_path = Path(load_file_path)
    save_file_path = Path(save_file_path)
    validate_conversion_paths(load_file_path, save_file_path)

    if mode not in hi_security_rules.CONVERSION_MODES:
        raise ValueError(f"対応していない変換モードです: {mode}")
    normalized_mode: str = normalize_conversion_mode(mode)

    if load_file_path.suffix.lower() == ".pdf":
        raise ValueError("PDF 本文の読み込みは今回の対象外です。")

    if load_file_path.suffix.lower() in document_converter_rules.DOCUMENT_EXTENSIONS:
        if repair_mode:
            raise ValueError("文書ファイルは修復モードでは使用できません。")
        if save_file_path.suffix.lower() not in {".md", ".markdown"}:
            raise ValueError(
                "文書ファイルは先に Markdown（.md）として保存し、編集後に WordPress HTML へ変換してください。"
            )
        if load_file_path.resolve() == save_file_path.resolve():
            raise ValueError("変換元の文書ファイルは上書きできません。")
        write_save_file(
            save_file_path,
            convert_document_to_markdown(load_file_path),
            load_file_path=load_file_path,
        )
        return

    load_file: str = read_load_file(load_file_path)
    if repair_mode:
        save_file = repair_wordpress_html(load_file, normalized_mode)
        write_save_file(save_file_path, save_file, load_file_path=load_file_path)
        return

    converter: Callable[[str], str] = select_converter(load_file_path, load_file)
    save_file: str = converter(load_file)
    if normalized_mode in hi_security_rules.SAFE_CONVERSION_MODES:
        save_file = apply_hi_security_filter(save_file)
    save_file = _rewrite_with_final_check(
        save_file,
        normalized_mode,
        requested_mode=mode,
        preserve_breaks=converter.__module__ != "converters.html_converter",
    )

    write_save_file(save_file_path, save_file, load_file_path=load_file_path)


def convert_text_content(
    load_file: str,
    load_file_path: str | Path = "article.prewp_txt",
    mode: str = hi_security_rules.NORMAL_MODE,
) -> str:
    """保存前の文字列を、ファイルI/OなしでWordPress Gutenberg向けHTMLへ変換します。"""
    validate_load_data(load_file)
    if mode not in hi_security_rules.CONVERSION_MODES:
        raise ValueError(f"対応していない変換モードです: {mode}")
    normalized_mode: str = normalize_conversion_mode(mode)

    converter: Callable[[str], str] = select_converter(load_file_path, load_file)
    save_file: str = converter(load_file)
    if normalized_mode in hi_security_rules.SAFE_CONVERSION_MODES:
        save_file = apply_hi_security_filter(save_file)
    save_file = _rewrite_with_final_check(
        save_file,
        normalized_mode,
        requested_mode=mode,
        preserve_breaks=converter.__module__ != "converters.html_converter",
    )
    return save_file


def _rewrite_with_final_check(
    save_file: str,
    mode: str,
    *,
    requested_mode: str,
    preserve_breaks: bool = False,
) -> str:
    """書式調整と最終検査をまとめ、保存の責務と分離します。"""
    result = apply_rewrite_style(save_file, mode, preserve_breaks=preserve_breaks)
    if requires_safe_output(requested_mode):
        validate_safe_output(result)
    return result


def main() -> None:
    """コマンドライン引数またはGUIからWordPress Gutenberg向けHTMLへ変換します。"""
    parser = argparse.ArgumentParser(
        description="平文、Markdown、HTMLをWordPress Gutenberg向けHTMLへ変換します。"
    )
    parser.add_argument("load_file_path", nargs="?", help="変換したいファイルのパス")
    parser.add_argument("save_file_path", nargs="?", help="変換後HTMLを保存するパス")
    parser.add_argument(
        "--mode",
        choices=hi_security_rules.CONVERSION_MODES,
        default=hi_security_rules.NORMAL_MODE,
        help="変換モードを選びます",
    )
    parser.add_argument(
        "--gui", action="store_true", help="ファイル選択画面で変換します"
    )
    parser.add_argument(
        "--repair", action="store_true", help="既存のWordPressコードを修復します"
    )
    parser.add_argument(
        "--edit-text",
        action="store_true",
        help=".txtをWordPress変換用に整えるtext_editorを開きます",
    )
    args: argparse.Namespace = parser.parse_args()

    if args.edit_text:
        run_text_editor(args.load_file_path)
        return

    if args.gui or not args.load_file_path or not args.save_file_path:
        run_gui(convert_file)
        return

    convert_file(
        args.load_file_path,
        args.save_file_path,
        mode=args.mode,
        repair_mode=args.repair,
    )
    print(f"変換が完了しました: {args.save_file_path}")


if __name__ == "__main__":
    main()
