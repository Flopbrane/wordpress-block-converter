"""実行環境に依存するテスト用リンクの作成をまとめる。"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest


@pytest.fixture
def make_symlink() -> Callable[[Path, Path], None]:
    """Windowsの作成権限不足だけを未検証として区別する。"""
    def create_link(link: Path, target: Path) -> None:
        try:
            link.symlink_to(target, target_is_directory=target.is_dir())
        except OSError as error:
            if getattr(error, "winerror", None) == 1314:
                pytest.skip("Windowsのシンボリックリンク作成権限がないため実リンク検証は未実施")
            raise

    return create_link
