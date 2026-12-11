"""区切り値ファイル変換用の辞書ファイルです。"""

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

from typing import Any

from dictionaries.rule_loader import get_rule as _rule


def __getattr__(name: str) -> Any:
    """JSONの変換辞書を読み込みます。"""
    return _rule("dictionaries.separated_values_dict", name)
