"""文書入力の読み込み量と構造を制限します。"""

from __future__ import annotations

import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

MAX_DOCUMENT_BYTES = 32 * 1024 * 1024
MAX_ZIP_ENTRIES = 4096
MAX_MEMBER_BYTES = 16 * 1024 * 1024
MAX_TOTAL_BYTES = 128 * 1024 * 1024
MAX_COMPRESSION_RATIO = 200
MAX_XML_DEPTH = 128
MAX_XML_NODES = 200_000
MAX_RTF_DEPTH = 256
MAX_RTF_SECONDS = 5.0


def read_document(load_file_path: str | Path) -> bytes:
    with Path(load_file_path).open("rb") as load_file:
        load_data = load_file.read(MAX_DOCUMENT_BYTES + 1)
    if len(load_data) > MAX_DOCUMENT_BYTES:
        raise ValueError("文書の入力サイズが上限を超えています。")
    return load_data


def validate_archive(archive: zipfile.ZipFile) -> None:
    entries = archive.infolist()
    if len(entries) > MAX_ZIP_ENTRIES:
        raise ValueError("DOCXのZIP項目数が上限を超えています。")
    names: set[str] = set()
    total = 0
    for entry in entries:
        if entry.filename in names:
            raise ValueError("DOCXに重複したZIP項目があります。")
        names.add(entry.filename)
        if entry.flag_bits & 1 or entry.compress_type not in {
            zipfile.ZIP_STORED,
            zipfile.ZIP_DEFLATED,
        }:
            raise ValueError("暗号化または未対応の圧縮形式のDOCXです。")
        total += entry.file_size
        if (
            entry.file_size > MAX_MEMBER_BYTES
            or total > MAX_TOTAL_BYTES
            or entry.file_size > max(entry.compress_size, 1) * MAX_COMPRESSION_RATIO
        ):
            raise ValueError("DOCXの展開量または圧縮率が上限を超えています。")


class _LimitedTreeBuilder(ET.TreeBuilder):
    def __init__(self) -> None:
        super().__init__()
        self.depth = 0
        self.nodes = 0

    def start(self, tag, attrs):
        self.depth += 1
        self.nodes += 1
        if self.depth > MAX_XML_DEPTH or self.nodes > MAX_XML_NODES:
            raise ValueError("文書XMLの深さまたは要素数が上限を超えています。")
        return super().start(tag, attrs)

    def end(self, tag):
        element = super().end(tag)
        self.depth -= 1
        return element

    def doctype(self, name, pubid, system):
        raise ValueError("文書XMLのDOCTYPE宣言は使用できません。")


def read_archive_xml(archive: zipfile.ZipFile, name: str) -> ET.Element:
    with archive.open(name) as load_file:
        load_data = load_file.read(MAX_MEMBER_BYTES + 1)
    if len(load_data) > MAX_MEMBER_BYTES:
        raise ValueError("文書XMLのサイズが上限を超えています。")
    return ET.fromstring(load_data, parser=ET.XMLParser(target=_LimitedTreeBuilder()))
