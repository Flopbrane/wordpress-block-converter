"""文書を Markdown に取り出す経路のテスト。"""
from __future__ import annotations

import zipfile
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

import pytest

from converters.document_converter import (
    LIBREOFFICE_DOWNLOAD_URL,
    LibreOfficeNotFoundError,
    convert_document_to_markdown,
)
from main import convert_file
from text_editor.editor_frame import (
    create_default_markdown_save_file_path,
    is_markdown_editor_path,
    offer_libreoffice_download,
)


def test_docx_to_markdown_then_wordpress(tmp_path: Path) -> None:
    load_file_path = tmp_path / "article.docx"
    markdown_path = tmp_path / "article.md"
    wordpress_path = tmp_path / "article.wp_html"
    document = (
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<w:body><w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr><w:r><w:t>見出し</w:t></w:r></w:p>'
        '<w:p><w:r><w:t>本文 </w:t></w:r><w:hyperlink r:id="rId1"><w:r><w:t>参照</w:t></w:r></w:hyperlink></w:p>'
        '<w:tbl><w:tr><w:tc><w:p><w:r><w:t>種類</w:t></w:r></w:p></w:tc>'
        '<w:tc><w:p><w:r><w:t>説明</w:t></w:r></w:p></w:tc></w:tr>'
        '<w:tr><w:tc><w:p><w:r><w:t>A</w:t></w:r></w:p></w:tc>'
        '<w:tc><w:p><w:r><w:t>B</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>'
    )
    relationships = (
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Target="https://example.com"/></Relationships>'
    )
    with zipfile.ZipFile(load_file_path, "w") as archive:
        archive.writestr("word/document.xml", document)
        archive.writestr("word/_rels/document.xml.rels", relationships)
    original_bytes = load_file_path.read_bytes()

    convert_file(load_file_path, markdown_path)
    markdown = markdown_path.read_text(encoding="utf-8")
    assert "## 見出し" in markdown
    assert "本文 [参照](https://example.com)" in markdown
    assert "| 種類 | 説明 |" in markdown
    assert load_file_path.read_bytes() == original_bytes
    convert_file(markdown_path, wordpress_path)
    assert "<!-- wp:heading" in wordpress_path.read_text(encoding="utf-8")


def test_rtf_unicode_and_escaped_japanese(tmp_path: Path) -> None:
    load_file_path = tmp_path / "article.rtf"
    escaped = "".join(f"\\'{byte:02x}" for byte in "日本".encode("cp932"))
    suffix = "".join(f"\\u{ord(char)}?" for char in "次の段落")
    load_file_path.write_bytes(("{\\rtf1\\ansi\\ansicpg932{\\fonttbl{\\f0 Test;}}" +
                                f"\\u{ord('試')}? " + escaped + "\\par " + suffix + "}").encode("ascii"))
    assert convert_document_to_markdown(load_file_path) == "試 日本\n\n次の段落\n"


def test_document_editor_requires_markdown_save(tmp_path: Path) -> None:
    load_file_path = tmp_path / "draft.docx"
    assert is_markdown_editor_path(load_file_path)
    assert create_default_markdown_save_file_path(load_file_path) == tmp_path / "draft.md"
    with pytest.raises(ValueError, match="Markdown"):
        convert_file(load_file_path, tmp_path / "draft.wp_html")


def test_legacy_doc_without_converter_reports_next_step(tmp_path: Path) -> None:
    load_file_path = tmp_path / "legacy.doc"
    load_file_path.write_bytes(b"legacy")
    with patch("converters.document_converter.shutil.which", return_value=None), \
         patch("converters.document_converter.Path.is_file", return_value=False), \
         pytest.raises(LibreOfficeNotFoundError, match="libreoffice.org/download"):
        convert_document_to_markdown(load_file_path)


def test_libreoffice_dialog_opens_official_site_only_when_selected() -> None:
    with patch("text_editor.editor_frame.messagebox.askyesno", return_value=False), \
         patch("text_editor.editor_frame.webbrowser.open") as open_site:
        offer_libreoffice_download(None)
        open_site.assert_not_called()

    with patch("text_editor.editor_frame.messagebox.askyesno", return_value=True), \
         patch("text_editor.editor_frame.webbrowser.open", return_value=True) as open_site:
        offer_libreoffice_download(None)
        open_site.assert_called_once_with(LIBREOFFICE_DOWNLOAD_URL)

    with patch("text_editor.editor_frame.messagebox.askyesno", return_value=True), \
         patch("text_editor.editor_frame.webbrowser.open", return_value=False), \
         patch("text_editor.editor_frame.messagebox.showwarning") as warning:
        offer_libreoffice_download(None)
        warning.assert_called_once()


def test_legacy_doc_uses_temporary_docx(tmp_path: Path) -> None:
    load_file_path = tmp_path / "legacy.doc"
    load_file_path.write_bytes(b"legacy")

    def create_docx(command: list[str], **_kwargs: object) -> CompletedProcess[str]:
        outdir = Path(command[command.index("--outdir") + 1])
        with zipfile.ZipFile(outdir / "legacy.docx", "w") as archive:
            archive.writestr(
                "word/document.xml",
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>旧文書</w:t></w:r></w:p></w:body></w:document>',
            )
        return CompletedProcess(command, 0, "", "")

    with patch("converters.document_converter.shutil.which", return_value="soffice"), \
         patch("converters.document_converter.subprocess.run", side_effect=create_docx):
        assert convert_document_to_markdown(load_file_path) == "旧文書\n"


def test_pdf_is_not_a_document_input(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="対応していません"):
        convert_document_to_markdown(tmp_path / "sample.pdf")
