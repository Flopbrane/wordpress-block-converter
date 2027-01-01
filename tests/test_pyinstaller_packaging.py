"""PyInstallerの辞書収録設定を確認するテストです。"""

from __future__ import annotations

import ast
import json
import shutil
import subprocess
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _spec_data_files(project_root: Path) -> list[tuple[str, str]]:
    tree = ast.parse((PROJECT_ROOT / "wp-converter.spec").read_text(encoding="utf-8"))
    context = {"Path": Path, "SPECPATH": str(project_root)}
    assignment = next(
        node
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == "dictionary_data"
            for target in node.targets
        )
    )
    context["dictionary_data"] = eval(
        compile(ast.Expression(assignment.value), "<spec-data>", "eval"), context
    )
    analysis = next(
        node.value
        for node in tree.body
        if isinstance(node, ast.Assign)
        and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Name)
        and node.value.func.id == "Analysis"
    )
    expression = next(
        keyword.value for keyword in analysis.keywords if keyword.arg == "datas"
    )
    return eval(compile(ast.Expression(expression), "<spec-data>", "eval"), context)


def test_spec_bundles_all_runtime_json_files() -> None:
    spec_text = (PROJECT_ROOT / "wp-converter.spec").read_text(encoding="utf-8")

    packaged = {
        (PROJECT_ROOT / source).resolve(): destination
        for source, destination in _spec_data_files(PROJECT_ROOT)
    }
    for load_file_path in (PROJECT_ROOT / "dictionaries").rglob("*.json"):
        assert Path(packaged[load_file_path.resolve()]) == load_file_path.parent.relative_to(PROJECT_ROOT)
    assert packaged[PROJECT_ROOT / "correct_data.json"] == "."
    assert "contents_directory='_internal'" in spec_text
    assert "collect_submodules('blocks')" in spec_text


def test_spec_collects_new_dictionary_without_editing_manifest(tmp_path: Path) -> None:
    folder = tmp_path / "dictionaries" / "standard_dict"
    folder.mkdir(parents=True)
    future = folder / "standard_future.json"
    future.write_text("{}", encoding="utf-8")
    assert (str(future), str(Path("dictionaries/standard_dict"))) in _spec_data_files(tmp_path)


def test_build_script_verifies_bundled_json_and_executable() -> None:
    build_script = (PROJECT_ROOT / "build.ps1").read_text(encoding="utf-8")

    for required_text in (
        "replace_tables.json",
        "*.json",
        "standard_rules.json",
        "replace_blocks.json",
        "standard_markers.json",
        "ExistingDictionaryData",
        "PortableDictionaryRoot",
        "correct_data.json",
        "ConvertFrom-Json",
        "Get-FileHash",
        "wp-converter.exe",
        "WP_CONVERTER_PYTHON",
        "venv_wp_conv312",
        "venv_wp_conv314",
    ):
        assert required_text in build_script


def test_runtime_json_files_are_valid() -> None:
    import json

    for relative_path in (
        Path("dictionaries/replace_dict/replace_tables.json"),
        Path("dictionaries/lint_reference.json"),
        Path("dictionaries/standard_dict/standard_rules.json"),
        Path("dictionaries/standard_dict/standard_markers.json"),
        Path("dictionaries/replace_dict/replace_blocks.json"),
        Path("correct_data.json"),
    ):
        load_file_path = PROJECT_ROOT / relative_path
        json.loads(load_file_path.read_text(encoding="utf-8-sig"))


def test_development_requirements_include_pyinstaller() -> None:
    requirements = (PROJECT_ROOT / "requestments_dev.txt").read_text(encoding="utf-8")

    assert "pyinstaller==6.22.2" in requirements.casefold()
    assert "markdown-it-py==4.4.0" in requirements
    assert "mdurl==0.1.2" in requirements
    runtime = (PROJECT_ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "markdown-it-py==4.4.0" in runtime
    assert "mdurl==0.1.2" in runtime


@pytest.mark.parametrize("preserve", [False, True])
def test_build_refreshes_dictionary_and_keeps_backup(
    tmp_path: Path, preserve: bool
) -> None:
    shell = shutil.which("pwsh")
    if shell is None:
        pytest.skip("PowerShell is required for the build script integration test")
    shutil.copy2(PROJECT_ROOT / "build.ps1", tmp_path / "build.ps1")
    shutil.copy2(PROJECT_ROOT / "wp-converter.spec", tmp_path / "wp-converter.spec")
    shutil.copytree(
        PROJECT_ROOT / "dictionaries",
        tmp_path / "dictionaries",
        ignore=shutil.ignore_patterns("*.py", "__pycache__"),
    )
    shutil.copy2(PROJECT_ROOT / "correct_data.json", tmp_path / "correct_data.json")
    # Simulate only PyInstaller's output; run the real packaging and hash checks.
    fake_python = tmp_path / "fake_python.ps1"
    fake_python.write_text(
        """
if ($args -contains "--version") { Write-Output "test-builder"; exit 0 }
$project = Split-Path -Parent $PSCommandPath
$dist = Join-Path $project "dist/wp-converter"
$internal = Join-Path $dist "_internal"
$null = New-Item -ItemType Directory -Path $internal -Force
Copy-Item -LiteralPath (Join-Path $project "dictionaries") -Destination $internal -Recurse -Force
Copy-Item -LiteralPath (Join-Path $project "correct_data.json") -Destination $internal -Force
Set-Content -LiteralPath (Join-Path $dist "wp-converter.exe") -Value "test-only placeholder"
exit 0
""",
        encoding="utf-8",
    )
    external = tmp_path / "dist/wp-converter/dictionaries"
    external.mkdir(parents=True)
    old_data = b'{"old_customization": true}'
    (external / "block_templates.json").write_bytes(old_data)
    command = [
        shell,
        "-NoProfile",
        "-File",
        str(tmp_path / "build.ps1"),
        "-PythonPath",
        str(fake_python),
    ]
    if preserve:
        command.append("-PreserveEditableDictionaries")
    result = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    source_data = (tmp_path / "dictionaries/replace_dict/replace_blocks.json").read_bytes()
    assert (external / "replace_dict/replace_blocks.json").read_bytes() == (
        old_data if preserve else source_data
    )
    assert (
        external.parent / "_internal/dictionaries/replace_dict/replace_blocks.json"
    ).read_bytes() == source_data
    backups = list(
        (tmp_path / "dist/dictionary-backups").glob("*/block_templates.json")
    )
    assert len(backups) == 1 and backups[0].read_bytes() == old_data
    for name in ("standard_dict/standard_rules.json", "standard_dict/standard_markers.json", "replace_dict/replace_tables.json"):
        assert json.loads((external / name).read_text(encoding="utf-8-sig"))


def test_build_validation_includes_all_dictionaries() -> None:
    shell = shutil.which("pwsh")
    if shell is None:
        pytest.skip("PowerShell is required for the build validation test")
    result = subprocess.run(
        [
            shell,
            "-NoProfile",
            "-File",
            str(PROJECT_ROOT / "build.ps1"),
            "-ValidateOnly",
        ],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    for load_file_path in (PROJECT_ROOT / "dictionaries").rglob("*.json"):
        assert load_file_path.name in result.stdout
