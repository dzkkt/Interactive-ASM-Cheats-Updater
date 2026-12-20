param(
    [string]$Python = "python",
    [string]$UpxDir = ""
)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$app = Join-Path $repo "Interactive ASM Cheats Updater"
$dist = Join-Path $repo "dist"
$work = Join-Path $repo "build"
$icon = Join-Path $app "xcw.ico"

$common = @(
    "-m", "PyInstaller", "--noconfirm", "--clean",
    "--onefile", "--windowed", "--icon", $icon,
    "--collect-all", "keystone", "--collect-all", "zbic", "--collect-submodules", "nsz",
    "--hidden-import", "utilities.NszDecompressor",
    "--distpath", $dist, "--workpath", $work, "--specpath", $work
)
if ($UpxDir -ne "") {
    $common += @("--upx-dir", $UpxDir)
}

Push-Location $app
try {
    foreach ($name in @("main_en", "main_cn")) {
        Write-Host "Building $name.exe ..."
        & $Python @common "--name=$name" "$name.py"
        if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed for $name" }
    }
} finally {
    Pop-Location
}

Write-Host "Built:"
Get-ChildItem $dist -Filter "main_*.exe" | ForEach-Object {
    "{0}  ({1:N1} MiB)" -f $_.FullName, ($_.Length / 1MB)
}
