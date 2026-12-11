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
$PortableDictionaryRoot = Join-Path $DistRoot "dictionaries"
$EditableDictionaryNames = @("conversion_rules.json", "block_templates.json", "table_block_templates.json")
$ExistingDictionaryData = @{}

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
        Source = Join-Path $ProjectRoot "dictionaries\conversion_rules.json"
        Bundled = Join-Path $InternalRoot "dictionaries\conversion_rules.json"
    },
    @{
        Source = Join-Path $ProjectRoot "dictionaries\block_templates.json"
        Bundled = Join-Path $InternalRoot "dictionaries\block_templates.json"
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

foreach ($DictionaryName in $EditableDictionaryNames) {
    $ExistingDictionaryPath = Join-Path $PortableDictionaryRoot $DictionaryName
    if (Test-Path -LiteralPath $ExistingDictionaryPath -PathType Leaf) {
        Assert-ValidJson -Path $ExistingDictionaryPath
        $ExistingDictionaryData[$DictionaryName] = [System.IO.File]::ReadAllBytes($ExistingDictionaryPath)
    }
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

$null = New-Item -ItemType Directory -Path $PortableDictionaryRoot -Force
foreach ($DictionaryName in $EditableDictionaryNames) {
    $PortableDictionaryPath = Join-Path $PortableDictionaryRoot $DictionaryName
    if ($ExistingDictionaryData.ContainsKey($DictionaryName)) {
        [System.IO.File]::WriteAllBytes($PortableDictionaryPath, $ExistingDictionaryData[$DictionaryName])
    }
    else {
        $DictionarySource = Join-Path (Join-Path $ProjectRoot "dictionaries") $DictionaryName
        Copy-Item -LiteralPath $DictionarySource -Destination $PortableDictionaryPath -Force
    }
    Assert-ValidJson -Path $PortableDictionaryPath
}

foreach ($ReadmeName in @("readme.txt", "readme_jp.txt")) {
    $ReadmeSource = Join-Path $ProjectRoot $ReadmeName
    if (Test-Path -LiteralPath $ReadmeSource -PathType Leaf) {
        Copy-Item -LiteralPath $ReadmeSource -Destination (Join-Path $DistRoot $ReadmeName) -Force
    }
}

Write-Host "Build completed: $ExecutablePath"
Write-Host "Bundled JSON verification: passed ($($RequiredDataFiles.Count) files)"
Write-Host "Portable correct_data.json: $PortableCorrectDataPath"
Write-Host "Editable dictionaries: $PortableDictionaryRoot"
