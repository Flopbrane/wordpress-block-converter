"""Compare Gutenberg output with the snapshots taken before relocating dictionaries."""

import json
from hashlib import sha256
from pathlib import Path

import pytest

from main import convert_text_content

_CASES = json.loads(
    (Path(__file__).parent / "fixtures/dictionary_conversion_baseline.json").read_text(
        encoding="utf-8"
    )
)


@pytest.mark.parametrize(
    ("load_file_path", "mode"),
    [(name, mode) for name, case in _CASES.items() for mode in case["sha256"]],
)
def test_conversion_matches_before_dictionary_relocation(
    load_file_path: str, mode: str
) -> None:
    case = _CASES[load_file_path]
    save_data = convert_text_content(case["source"], load_file_path, mode)
    assert sha256(save_data.encode("utf-8")).hexdigest() == case["sha256"][mode]
