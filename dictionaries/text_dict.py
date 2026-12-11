"""平文テキスト変換用の辞書ファイルです"""

from typing import Any

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from dictionaries.rule_loader import get_rule as _rule


def __getattr__(name: str) -> Any:
    """JSONの変換辞書を読み込みます。"""
    return _rule("dictionaries.text_dict", name)
