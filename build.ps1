param(
    [string]$PythonPath = ""
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$SpecPath = Join-Path $ProjectRoot "wp-converter.spec"
$DistRoot = Join-Path $ProjectRoot "dist\wp-converter"
$InternalRoot = Join-Path $DistRoot "_internal"
$PortableCorrectDataPath = Join-Path $DistRoot "correct_data.json"
$ExistingCorrectDataBytes = $null

$RequiredDataFiles = @(
    @{
        Source = Join-Path $ProjectRoot "dictionaries\table_block_templates.json"
        Bundled = Join-Path $InternalRoot "dictionaries\table_block_templates.json"
    },
    @{
        Source = Join-Path $ProjectRoot "dictionaries\lint_reference.json"
        Bundled = Join-Path $InternalRoot "dictionaries\lint_reference.json"
    },
    @{
        Source = Join-Path $ProjectRoot "correct_data.json"
        Bundled = Join-Path $InternalRoot "correct_data.json"
    }
)

function Assert-ValidJson {
    param([string]$Path)

    try {
        $null = Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
    }
    catch {
        throw "JSON validation failed: $Path`n$($_.Exception.Message)"
    }
}

function Resolve-BuildPython {
    param([string]$RequestedPython)

    $Candidates = @()
    if ($RequestedPython) {
        $RequestedCommand = Get-Command $RequestedPython -ErrorAction SilentlyContinue
        if ($RequestedCommand) {
            $Candidates += $RequestedCommand.Source
        }
        elseif (Test-Path -LiteralPath $RequestedPython -PathType Leaf) {
            $Candidates += (Resolve-Path -LiteralPath $RequestedPython).Path
        }
        else {
            throw "The requested Python executable was not found: $RequestedPython"
        }
    }
    else {
        if ($env:WP_CONVERTER_PYTHON) {
            $Candidates += $env:WP_CONVERTER_PYTHON
        }
        $Candidates += Join-Path $ProjectRoot ".venv\Scripts\python.exe"
        $Candidates += "D:\Dev\venvs\venv_wp_conv312\Scripts\python.exe"
        $SystemPython = Get-Command python -ErrorAction SilentlyContinue
        if ($SystemPython) {
            $Candidates += $SystemPython.Source
        }
    }

    foreach ($Candidate in ($Candidates | Select-Object -Unique)) {
        if (-not (Test-Path -LiteralPath $Candidate -PathType Leaf)) {
            continue
        }
        & $Candidate -m PyInstaller --version *> $null
        if ($LASTEXITCODE -eq 0) {
            return (Resolve-Path -LiteralPath $Candidate).Path
        }
    }

    throw "Python with PyInstaller was not found. Install requestments_dev.txt or pass -PythonPath."
}

if (-not (Test-Path -LiteralPath $SpecPath)) {
    throw "PyInstaller spec file was not found: $SpecPath"
}

foreach ($DataFile in $RequiredDataFiles) {
    if (-not (Test-Path -LiteralPath $DataFile.Source -PathType Leaf)) {
        throw "Required data file was not found: $($DataFile.Source)"
    }
    Assert-ValidJson -Path $DataFile.Source
}

if (Test-Path -LiteralPath $PortableCorrectDataPath -PathType Leaf) {
    $ExistingCorrectDataBytes = [System.IO.File]::ReadAllBytes($PortableCorrectDataPath)
}

$BuildPython = Resolve-BuildPython -RequestedPython $PythonPath
Write-Host "Build Python: $BuildPython"

Push-Location $ProjectRoot
try {
    & $BuildPython -m PyInstaller --noconfirm --clean $SpecPath
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller build failed with exit code $LASTEXITCODE"
    }
}
finally {
    Pop-Location
}

$ExecutablePath = Join-Path $DistRoot "wp-converter.exe"
if (-not (Test-Path -LiteralPath $ExecutablePath -PathType Leaf)) {
    throw "Built executable was not found: $ExecutablePath"
}

foreach ($DataFile in $RequiredDataFiles) {
    if (-not (Test-Path -LiteralPath $DataFile.Bundled -PathType Leaf)) {
        throw "Bundled data file was not found: $($DataFile.Bundled)"
    }
    Assert-ValidJson -Path $DataFile.Bundled

    $SourceHash = (Get-FileHash -LiteralPath $DataFile.Source -Algorithm SHA256).Hash
    $BundledHash = (Get-FileHash -LiteralPath $DataFile.Bundled -Algorithm SHA256).Hash
    if ($SourceHash -ne $BundledHash) {
        throw "Bundled data hash mismatch: $($DataFile.Bundled)"
    }
}

if ($null -ne $ExistingCorrectDataBytes) {
    [System.IO.File]::WriteAllBytes($PortableCorrectDataPath, $ExistingCorrectDataBytes)
}
else {
    Copy-Item -LiteralPath (Join-Path $ProjectRoot "correct_data.json") -Destination $PortableCorrectDataPath
}
Assert-ValidJson -Path $PortableCorrectDataPath

foreach ($ReadmeName in @("readme.txt", "readme_jp.txt")) {
    $ReadmeSource = Join-Path $ProjectRoot $ReadmeName
    if (Test-Path -LiteralPath $ReadmeSource -PathType Leaf) {
        Copy-Item -LiteralPath $ReadmeSource -Destination (Join-Path $DistRoot $ReadmeName) -Force
    }
}

Write-Host "Build completed: $ExecutablePath"
Write-Host "Bundled JSON verification: passed ($($RequiredDataFiles.Count) files)"
Write-Host "Portable correct_data.json: $PortableCorrectDataPath"
