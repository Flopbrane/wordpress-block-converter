param(
    [string]$PythonPath = "D:\Dev\venvs\venv_wp_conv314\Scripts\python.exe",
    [switch]$PreserveEditableDictionaries,
    [switch]$ValidateOnly
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$SpecPath = Join-Path $ProjectRoot "wp-convertor314.spec"
$DistRoot = Join-Path $ProjectRoot "dist\wp-converter314"
$InternalRoot = Join-Path $DistRoot "_internal"
$PortableCorrectDataPath = Join-Path $DistRoot "correct_data.json"
$ExistingCorrectDataBytes = $null
$PortableConfigPath = Join-Path $DistRoot "config.json"
$ExistingConfigBytes = $null
$PortableDictionaryRoot = Join-Path $DistRoot "dictionaries"
$SourceDictionaryRoot = Join-Path $ProjectRoot "dictionaries"
$EditableDictionaryNames = @(
    "standard_dict\standard_rules.json",
    "standard_dict\standard_markers.json",
    "replace_dict\replace_blocks.json",
    "replace_dict\replace_tables.json"
)
$LegacyDictionaryNames = @{
    "standard_dict\standard_rules.json" = "conversion_rules.json"
    "replace_dict\replace_blocks.json" = "block_templates.json"
    "replace_dict\replace_tables.json" = "table_block_templates.json"
}
$RequiredDictionaryNames = $EditableDictionaryNames + @("lint_reference.json")
$ExistingDictionaryData = @{}
$DictionaryBackupData = @{}

$RequiredDataFiles = @(
    foreach ($DictionaryFile in Get-ChildItem -LiteralPath $SourceDictionaryRoot -Filter "*.json" -File -Recurse) {
        $RelativePath = $DictionaryFile.FullName.Substring($SourceDictionaryRoot.Length + 1)
        @{
            Source = $DictionaryFile.FullName
            Bundled = Join-Path (Join-Path $InternalRoot "dictionaries") $RelativePath
        }
    }
)
$RequiredDataFiles += @(
    @{
        Source = Join-Path $ProjectRoot "config.example.json"
        Bundled = Join-Path $InternalRoot "config.example.json"
    }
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

foreach ($DictionaryName in $RequiredDictionaryNames) {
    $DictionarySource = Join-Path $SourceDictionaryRoot $DictionaryName
    if (-not (Test-Path -LiteralPath $DictionarySource -PathType Leaf)) {
        throw "Required dictionary source was not found: $DictionarySource"
    }
}

if ($ValidateOnly) {
    $RequiredDataFiles.Source | ForEach-Object { Write-Host "Validated JSON: $_" }
    Write-Host "Build data validation: passed ($($RequiredDataFiles.Count) files)"
    return
}

if (Test-Path -LiteralPath $PortableCorrectDataPath -PathType Leaf) {
    $ExistingCorrectDataBytes = [System.IO.File]::ReadAllBytes($PortableCorrectDataPath)
}

# Portable config: snapshot
if (Test-Path -LiteralPath $PortableConfigPath -PathType Leaf) {
    $ExistingConfigBytes = [System.IO.File]::ReadAllBytes($PortableConfigPath)
    $ConfigBackupPath = Join-Path $ProjectRoot ("dist\config-backups\" + (Get-Date -Format "yyyyMMdd-HHmmss-fff") + "\config.json")
    $null = New-Item -ItemType Directory -Path (Split-Path -Parent $ConfigBackupPath) -Force
    [System.IO.File]::WriteAllBytes($ConfigBackupPath, $ExistingConfigBytes)
    Write-Host "Previous config backed up: $ConfigBackupPath"
}
# Portable config: snapshot end

foreach ($DictionaryName in $EditableDictionaryNames) {
    $CandidateNames = @($DictionaryName)
    if ($LegacyDictionaryNames.ContainsKey($DictionaryName)) {
        $CandidateNames += $LegacyDictionaryNames[$DictionaryName]
    }
    foreach ($CandidateName in $CandidateNames) {
        $ExistingDictionaryPath = Join-Path $PortableDictionaryRoot $CandidateName
        if (Test-Path -LiteralPath $ExistingDictionaryPath -PathType Leaf) {
            $Bytes = [System.IO.File]::ReadAllBytes($ExistingDictionaryPath)
            $DictionaryBackupData[$CandidateName] = $Bytes
            if (-not $ExistingDictionaryData.ContainsKey($DictionaryName)) {
                if ($PreserveEditableDictionaries) {
                    Assert-ValidJson -Path $ExistingDictionaryPath
                }
                $ExistingDictionaryData[$DictionaryName] = $Bytes
            }
        }
    }
}

if ($DictionaryBackupData.Count -gt 0) {
    $DictionaryBackupRoot = Join-Path $ProjectRoot ("dist\dictionary-backups314\" + (Get-Date -Format "yyyyMMdd-HHmmss-fff"))
    $null = New-Item -ItemType Directory -Path $DictionaryBackupRoot -Force
    foreach ($DictionaryName in $DictionaryBackupData.Keys) {
        $BackupPath = Join-Path $DictionaryBackupRoot $DictionaryName
        $null = New-Item -ItemType Directory -Path (Split-Path -Parent $BackupPath) -Force
        [System.IO.File]::WriteAllBytes($BackupPath, $DictionaryBackupData[$DictionaryName])
    }
    Write-Host "Previous editable dictionaries backed up: $DictionaryBackupRoot"
}

$BuildPython = Resolve-BuildPython -RequestedPython $PythonPath
Write-Host "Build Python: $BuildPython"
& $BuildPython -c "import sys; sys.exit(0 if sys.version_info[:2] == (3, 14) and sys.version_info[:3] >= (3, 14, 11) and sys.version_info.releaselevel == 'final' else 1)"
if ($LASTEXITCODE -ne 0) {
    throw "Python 3.14.11 or later in the 3.14 series is required for build314.ps1."
}
& $BuildPython (Join-Path $ProjectRoot "build_environment.py")
if ($LASTEXITCODE -ne 0) {
    throw "Build environment validation failed. Keep the existing venv and prepare a separate updated environment."
}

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

$ExecutablePath = Join-Path $DistRoot "wp-converter314.exe"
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

# Portable config: publish
if ($null -ne $ExistingConfigBytes) {
    [System.IO.File]::WriteAllBytes($PortableConfigPath, $ExistingConfigBytes)
}
else {
    Copy-Item -LiteralPath (Join-Path $ProjectRoot "config.example.json") -Destination $PortableConfigPath
}
Assert-ValidJson -Path $PortableConfigPath
# Portable config: publish end

$null = New-Item -ItemType Directory -Path $PortableDictionaryRoot -Force
foreach ($DictionaryName in $EditableDictionaryNames) {
    $PortableDictionaryPath = Join-Path $PortableDictionaryRoot $DictionaryName
    $null = New-Item -ItemType Directory -Path (Split-Path -Parent $PortableDictionaryPath) -Force
    if ($PreserveEditableDictionaries -and $ExistingDictionaryData.ContainsKey($DictionaryName)) {
        [System.IO.File]::WriteAllBytes($PortableDictionaryPath, $ExistingDictionaryData[$DictionaryName])
    }
    else {
        $DictionarySource = Join-Path $SourceDictionaryRoot $DictionaryName
        Copy-Item -LiteralPath $DictionarySource -Destination $PortableDictionaryPath -Force
    }
    Assert-ValidJson -Path $PortableDictionaryPath
    if (-not $PreserveEditableDictionaries) {
        $DictionarySource = Join-Path $SourceDictionaryRoot $DictionaryName
        if ((Get-FileHash -LiteralPath $DictionarySource -Algorithm SHA256).Hash -ne (Get-FileHash -LiteralPath $PortableDictionaryPath -Algorithm SHA256).Hash) {
            throw "Editable dictionary hash mismatch: $PortableDictionaryPath"
        }
    }
}

$DictionaryGuide = Join-Path $SourceDictionaryRoot "file_guide.md"
if (Test-Path -LiteralPath $DictionaryGuide -PathType Leaf) {
    Copy-Item -LiteralPath $DictionaryGuide -Destination $PortableDictionaryRoot -Force
}

foreach ($ReadmeName in @("readme.txt", "readme_jp.txt")) {
    $ReadmeSource = Join-Path $ProjectRoot $ReadmeName
    if (Test-Path -LiteralPath $ReadmeSource -PathType Leaf) {
        Copy-Item -LiteralPath $ReadmeSource -Destination (Join-Path $DistRoot $ReadmeName) -Force
    }
}

Write-Host "Build completed: $ExecutablePath"
& $BuildPython (Join-Path $ProjectRoot "build_environment.py") --save-file-path (Join-Path $DistRoot "build_environment.json")
if ($LASTEXITCODE -ne 0) {
    throw "Failed to record the build environment."
}
Write-Host "Bundled JSON verification: passed ($($RequiredDataFiles.Count) files)"
Write-Host "Portable correct_data.json: $PortableCorrectDataPath"
Write-Host "Portable config.json: $PortableConfigPath"
Write-Host "Editable dictionaries: $PortableDictionaryRoot"
