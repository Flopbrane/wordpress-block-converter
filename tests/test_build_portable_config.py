"""PyInstallerを起動せず、実ビルドスクリプトの設定配置処理を検証する。"""

from __future__ import annotations

import ast
import json
import shutil
import subprocess
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _section(load_data: str, name: str) -> str:
    return load_data.split(f"# Portable config: {name}\n", 1)[1].split(
        f"# Portable config: {name} end", 1,
    )[0]


@pytest.mark.parametrize("script_name", ["build.ps1", "build314.ps1"])
@pytest.mark.parametrize("existing", [None, b'{"default_open_folder":"D:/oka-lab/","other":true}\r\n', b'{invalid'])
def test_build_creates_config_and_preserves_existing_bytes(
    tmp_path: Path, script_name: str, existing: bytes | None,
) -> None:
    pwsh = shutil.which("pwsh")
    if pwsh is None:
        pytest.skip("PowerShell 7 is required to verify Windows build scripts")
    load_data = (PROJECT_ROOT / script_name).read_text(encoding="utf-8")
    template = (PROJECT_ROOT / "config.example.json").read_bytes()
    (tmp_path / "config.example.json").write_bytes(template)
    dist = tmp_path / "dist"
    dist.mkdir()
    config = dist / "config.json"
    if existing is not None:
        config.write_bytes(existing)
    quoted_root = str(tmp_path).replace("'", "''")
    script = f"""
$ErrorActionPreference = 'Stop'
$ProjectRoot = '{quoted_root}'
$PortableConfigPath = Join-Path $ProjectRoot 'dist/config.json'
$ExistingConfigBytes = $null
function Assert-ValidJson {{
    param([string]$Path)
    $null = Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json
}}
{_section(load_data, 'snapshot')}
# ビルドが出力フォルダーを作り直す状況を、テスト用ファイルだけで再現する。
if (Test-Path -LiteralPath $PortableConfigPath) {{
    Remove-Item -LiteralPath $PortableConfigPath
}}
{_section(load_data, 'publish')}
"""
    result = subprocess.run(
        [pwsh, "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert config.read_bytes() == (template if existing is None else existing)
    backups = list((dist / "config-backups").glob("*/config.json"))
    if existing is not None:
        assert len(backups) == 1 and backups[0].read_bytes() == existing
    else:
        assert not backups
    if existing == b'{invalid':
        assert result.returncode != 0
    else:
        assert result.returncode == 0, result.stderr
        assert json.loads(config.read_bytes()).get("default_open_folder") == (
            "" if existing is None else "D:/oka-lab/"
        )


@pytest.mark.parametrize("spec_name", ["wp-converter.spec", "wp-convertor314.spec"])
def test_spec_bundles_standard_config_template(spec_name: str) -> None:
    tree = ast.parse((PROJECT_ROOT / spec_name).read_text(encoding="utf-8"))
    analysis = next(
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "Analysis"
    )
    data = next(keyword.value for keyword in analysis.keywords if keyword.arg == "datas")
    assert any(
        isinstance(node, ast.Tuple)
        and [getattr(item, "value", None) for item in node.elts] == ["config.example.json", "."]
        for node in ast.walk(data)
    )
