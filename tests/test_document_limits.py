import io
import zipfile

import pytest

from converters import document_limits as limits
from converters.document_converter import (
    convert_rtf_to_markdown,
)


def test_document_size_is_bounded(tmp_path, monkeypatch):
    path = tmp_path / "sample.rtf"
    path.write_bytes(b"{\\rtf1 sample}")
    monkeypatch.setattr(limits, "MAX_DOCUMENT_BYTES", 4)
    with pytest.raises(ValueError, match="入力サイズ"):
        convert_rtf_to_markdown(path)


def test_archive_limits_use_small_fixtures(monkeypatch):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("one", "sample")
    with zipfile.ZipFile(data) as archive:
        for option, value in (
            ("MAX_ZIP_ENTRIES", 0),
            ("MAX_MEMBER_BYTES", 2),
            ("MAX_TOTAL_BYTES", 2),
            ("MAX_COMPRESSION_RATIO", 0),
        ):
            with monkeypatch.context() as context:
                context.setattr(limits, option, value)
                with pytest.raises(ValueError):
                    limits.validate_archive(archive)


def test_xml_depth_nodes_and_doctype_are_limited(monkeypatch):
    for content, option in (
        ("<a><b/></a>", "MAX_XML_DEPTH"),
        ("<a><b/></a>", "MAX_XML_NODES"),
    ):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as archive:
            archive.writestr("sample.xml", content)
        with zipfile.ZipFile(data) as archive, monkeypatch.context() as context:
            context.setattr(limits, option, 1)
            with pytest.raises(ValueError):
                limits.read_archive_xml(archive, "sample.xml")
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("sample.xml", "<!DOCTYPE a><a>sample</a>".encode("utf-16"))
    with zipfile.ZipFile(data) as archive, pytest.raises(ValueError, match="DOCTYPE"):
        limits.read_archive_xml(archive, "sample.xml")


def test_rtf_depth_and_time_are_bounded(tmp_path, monkeypatch):
    path = tmp_path / "sample.rtf"
    path.write_bytes(b"{\\rtf1{sample}}")
    with monkeypatch.context() as context:
        context.setattr(limits, "MAX_RTF_DEPTH", 2)
        with pytest.raises(ValueError, match="階層"):
            convert_rtf_to_markdown(path)
    monkeypatch.setattr(limits, "MAX_RTF_SECONDS", -1)
    with pytest.raises(ValueError, match="処理時間"):
        convert_rtf_to_markdown(path)


def test_broken_docx_keeps_original_and_existing_output(tmp_path):
    from main import convert_file

    source = tmp_path / "sample.docx"
    target = tmp_path / "sample.md"
    source.write_bytes(b"invalid document")
    target.write_text("keep")
    with pytest.raises(ValueError):
        convert_file(source, target)
    assert source.read_bytes() == b"invalid document"
    assert target.read_text() == "keep"
