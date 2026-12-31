"""Word/RTF 文書を編集用 Markdown に取り出します。"""

from __future__ import annotations

import codecs
import io
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from time import monotonic
from typing import Any
from xml.etree import ElementTree as ET

from converters import document_limits
from dictionaries.rule_loader import get_rule as _rule
from dictionaries.rule_loader import render_template as _template

LIBREOFFICE_DOWNLOAD_URL = "https://www.libreoffice.org/download/"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"


class LibreOfficeNotFoundError(RuntimeError):
    """古い .doc を読むための LibreOffice が見つからない場合のエラー。"""


def convert_document_to_markdown(load_file_path: str | Path) -> str:
    """元ファイルを変更せず、文書の内容を Markdown として返します。"""
    load_file_path = Path(load_file_path)
    suffix = load_file_path.suffix.lower()
    if suffix == ".docx":
        return convert_docx_to_markdown(load_file_path)
    if suffix == ".rtf":
        return convert_rtf_to_markdown(load_file_path)
    if suffix == ".doc":
        return convert_doc_to_markdown(load_file_path)
    raise ValueError(f"Markdown への文書変換に対応していません: {suffix}")


def _docx_text(element: ET.Element, links: dict[str, str]) -> str:
    chunks: list[str] = []
    for child in element:
        if child.tag == f"{W}hyperlink":
            label = _docx_text(child, links)
            target = links.get(child.get(f"{R}id", ""), "")
            if not target and child.get(f"{W}anchor"):
                target = f"#{child.get(f'{W}anchor')}"
            chunks.append(
                _template(
                    "markdown_source", "link", label=label, url=target, title_part=""
                )
                if target and label
                else label
            )
        elif child.tag == f"{W}t":
            chunks.append(child.text or "")
        elif child.tag == f"{W}tab":
            chunks.append(_template("markdown_source", "tab"))
        elif child.tag in {f"{W}br", f"{W}cr"}:
            chunks.append(_template("markdown_source", "hardbreak"))
        else:
            chunks.append(_docx_text(child, links))
    return "".join(chunks)


def _docx_paragraph(element: ET.Element, links: dict[str, str]) -> str:
    value = _docx_text(element, links).strip()
    if not value:
        return ""
    style = element.find(f"{W}pPr/{W}pStyle")
    name = style.get(f"{W}val", "") if style is not None else ""
    heading = re.fullmatch(
        _rule("converters.document_converter", "docx_paragraph_pattern_1"), name
    )
    if heading:
        return _template(
            "markdown_source",
            "heading",
            marks=_rule("dictionaries.markdown_dict", "MARKDOWN_HEADING_MARK")
            * int(heading.group(1)),
            text=value,
        )
    if element.find(f"{W}pPr/{W}numPr") is not None:
        return _template("markdown_source", "list_item", text=value)
    return value


def convert_docx_to_markdown(load_file_path: str | Path) -> str:
    """DOCX の段落、見出し、表、外部リンクを Markdown に取り出します。"""
    try:
        with zipfile.ZipFile(
            io.BytesIO(document_limits.read_document(load_file_path))
        ) as archive:
            document_limits.validate_archive(archive)
            body_xml = document_limits.read_archive_xml(archive, "word/document.xml")
            try:
                rel_xml = document_limits.read_archive_xml(
                    archive, "word/_rels/document.xml.rels"
                )
            except KeyError:
                rel_xml = ET.Element("relationships")
    except (OSError, zipfile.BadZipFile, KeyError, ET.ParseError) as error:
        raise ValueError(f"DOCX を読み取れません: {load_file_path}") from error
    links = {
        item.get("Id", ""): item.get("Target", "")
        for item in rel_xml.findall(f"{REL}Relationship")
    }
    body = body_xml.find(f"{W}body")
    if body is None:
        raise ValueError(f"DOCX に本文がありません: {load_file_path}")
    parts: list[str] = []
    for child in body:
        if child.tag == f"{W}p":
            paragraph = _docx_paragraph(child, links)
            if paragraph:
                parts.append(paragraph)
        elif child.tag == f"{W}tbl":
            rows: list[list[str]] = []
            for row in child.findall(f"{W}tr"):
                cells = []
                for cell in row.findall(f"{W}tc"):
                    value = " ".join(
                        filter(
                            None,
                            (
                                _docx_text(p, links).strip()
                                for p in cell.findall(f"{W}p")
                            ),
                        )
                    )
                    cells.append(value.replace("|", r"\|"))
                if cells:
                    rows.append(cells)
            if rows:
                width = max(map(len, rows))
                separator = _template("markdown_source", "table_cell_separator")
                table = [
                    _template(
                        "markdown_source",
                        "table_row",
                        cells=separator.join(row + [""] * (width - len(row))),
                    )
                    for row in rows
                ]
                table.insert(
                    1,
                    _template(
                        "markdown_source",
                        "table_row",
                        cells=separator.join(
                            [_template("markdown_source", "table_separator_cell")]
                            * width
                        ),
                    ),
                )
                parts.append("\n".join(table))
    result = "\n\n".join(parts).strip()
    if not result:
        raise ValueError(f"DOCX から本文を取り出せませんでした: {load_file_path}")
    return result + "\n"


def convert_rtf_to_markdown(load_file_path: str | Path) -> str:
    """RTF の本文を Unicode と指定された ANSI コードページで読みます。"""
    data = document_limits.read_document(load_file_path)
    if not data.lstrip().startswith(b"{\\rtf"):
        raise ValueError(f"RTF 形式ではありません: {load_file_path}")
    source = data.decode("latin-1")
    match = re.search(
        _rule("converters.document_converter", "convert_rtf_to_markdown_pattern_1"),
        source,
    )
    encoding = f"cp{match.group(1)}" if match else "cp1252"
    try:
        codecs.lookup(encoding)
    except LookupError as error:
        raise ValueError(f"RTF の文字コードに対応していません: {encoding}") from error
    stack = [(False, 1)]
    ignored = {
        "fonttbl",
        "colortbl",
        "stylesheet",
        "info",
        "pict",
        "object",
        "header",
        "footer",
    }
    output: list[str] = []
    pending = bytearray()
    skip = 0

    def flush() -> None:
        if pending:
            if not stack[-1][0]:
                output.append(pending.decode(encoding, errors="replace"))
            pending.clear()

    pos = 0
    iterations = 0
    deadline = monotonic() + document_limits.MAX_RTF_SECONDS
    command_pattern = re.compile(
        _rule("converters.document_converter", "convert_rtf_to_markdown_pattern_3")
    )
    while pos < len(source):
        if iterations % 1024 == 0 and monotonic() > deadline:
            raise ValueError("RTFの処理時間が上限を超えています。")
        iterations += 1
        char = source[pos]
        if char == "{":
            flush()
            stack.append(stack[-1])
            if len(stack) > document_limits.MAX_RTF_DEPTH:
                raise ValueError("RTFのグループ階層が上限を超えています。")
            pos += 1
        elif char == "}":
            flush()
            if len(stack) == 1:
                raise ValueError(f"RTF のグループが不正です: {load_file_path}")
            stack.pop()
            pos += 1
        elif char == "\\":
            if pos + 1 >= len(source):
                break
            next_char = source[pos + 1]
            if next_char == "'" and pos + 3 < len(source):
                if skip:
                    skip -= 1
                elif not stack[-1][0]:
                    pending.append(int(source[pos + 2 : pos + 4], 16))
                pos += 4
                continue
            flush()
            if next_char.isalpha():
                command_match = command_pattern.match(source, pos)
                if command_match is None:
                    raise ValueError("RTFの制御語が不正です。")
                command, number = command_match.group(1), command_match.group(2)
                if command in ignored:
                    stack[-1] = (True, stack[-1][1])
                elif command == "uc" and number:
                    stack[-1] = (stack[-1][0], int(number))
                elif command == "u" and number:
                    if not stack[-1][0]:
                        codepoint = int(number) % 65536
                        output.append(
                            chr(codepoint)
                            if not 0xD800 <= codepoint <= 0xDFFF
                            else "\ufffd"
                        )
                    skip = stack[-1][1]
                elif not stack[-1][0]:
                    if command in {"par", "line"}:
                        output.append("\n\n" if command == "par" else "\n")
                    elif command == "tab":
                        output.append("\t")
                pos += len(command_match.group(0))
            else:
                if next_char == "*":
                    stack[-1] = (True, stack[-1][1])
                elif skip:
                    skip -= 1
                elif not stack[-1][0] and next_char in "{}\\":
                    output.append(next_char)
                pos += 2
        else:
            flush()
            if skip:
                skip -= 1
            elif not stack[-1][0] and char not in "\r\n":
                output.append(char)
            pos += 1
    flush()
    if len(stack) != 1:
        raise ValueError(f"RTF のグループが閉じていません: {load_file_path}")
    result = re.sub(
        _rule("converters.document_converter", "convert_rtf_to_markdown_pattern_2"),
        "\n\n",
        "".join(output),
    ).strip()
    if not result:
        raise ValueError(f"RTF から本文を取り出せませんでした: {load_file_path}")
    return result + "\n"


def convert_doc_to_markdown(load_file_path: str | Path) -> str:
    """LibreOffice がある場合、旧 DOC を一時 DOCX に変換して読みます。"""
    load_data = document_limits.read_document(load_file_path)
    executable = shutil.which("soffice") or shutil.which("libreoffice")
    if executable is None:
        for candidate in (
            Path("C:/Program Files/LibreOffice/program/soffice.exe"),
            Path("C:/Program Files (x86)/LibreOffice/program/soffice.exe"),
        ):
            if candidate.is_file():
                executable = str(candidate)
                break
    if executable is None:
        raise LibreOfficeNotFoundError(
            ".doc の読み込みには LibreOffice が必要です。"
            f"公式サイトから別途インストールしてください: {LIBREOFFICE_DOWNLOAD_URL} "
            "または .docx として保存し直してください。"
        )
    with tempfile.TemporaryDirectory(prefix="wpconv_doc_") as temporary_dir:
        staged_document = Path(temporary_dir) / Path(load_file_path).name
        staged_document.write_bytes(load_data)
        profile = (Path(temporary_dir) / "profile").as_uri()
        try:
            result = subprocess.run(
                [
                    executable,
                    f"-env:UserInstallation={profile}",
                    "--headless",
                    "--norestore",
                    "--convert-to",
                    "docx",
                    "--outdir",
                    temporary_dir,
                    str(staged_document),
                ],
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
                cwd=temporary_dir,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ValueError(f".doc の変換に失敗しました: {load_file_path}") from error
        converted = Path(temporary_dir) / f"{Path(load_file_path).stem}.docx"
        if result.returncode != 0 or not converted.is_file():
            raise ValueError(
                f".doc を DOCX に変換できませんでした: {result.stderr.strip() or result.stdout.strip()}"
            )
        return convert_docx_to_markdown(converted)


def convert_pdf_to_gutenberg(load_file_path: str | Path) -> str:
    """PDF は構造の確認が必要なため今回は扱いません。"""
    raise NotImplementedError("PDF 変換は今回の対象外です。")


def __getattr__(name: str) -> Any:
    """JSONの変換辞書を読み込みます。"""
    return _rule("converters.document_converter", name)
