"""Hi-Security Mode用の安全化ルールです。"""

#########################
# Author: F.Kurokawa
# Description:
#
#########################
from __future__ import annotations

from typing import Any

from dictionaries.rule_loader import get_rule as _rule


def normalize_conversion_mode(mode: str) -> str:
    """古いモード名を、現在の3段階モード名へ寄せます。"""
    return _rule("dictionaries.hi_security_dict", "MODE_ALIASES").get(mode, mode)


def __getattr__(name: str) -> Any:
    """JSONの変換辞書を読み込みます。"""
    return _rule("dictionaries.hi_security_dict", name)
