# Gets the latest games, compiles them with the menu into one program, and
# builds the installer into the dist folder.
#   -NoUpdate   use the games as they are in games\, without asking GitHub
param([switch]$NoUpdate)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$iscc = "C:\tools\Inno Setup 6\ISCC.exe"
$version = (Select-String -Path pyproject.toml -Pattern '^version = "(.+)"').Matches[0].Groups[1].Value

if (-not $NoUpdate) { & "$PSScriptRoot\update.ps1" }
uv run python stage.py
if ($LASTEXITCODE) { throw "The games could not be staged" }

uv run --group build pyinstaller --noconfirm --clean --windowed --log-level WARN `
    --name LEDGames --specpath build --collect-all accessible_output2 `
    --icon "$PSScriptRoot\assets\icon.ico" `
    --paths "$PSScriptRoot\build" --hidden-import games_imports `
    --add-data "$PSScriptRoot\assets;assets" `
    --add-data "$PSScriptRoot\build\games.json;." `
    --add-data "$PSScriptRoot\build\stage;games" main.py
if ($LASTEXITCODE) { throw "PyInstaller failed" }

# Ship our license, the games' and those of the libraries.
$licenses = "dist\LEDGames\licenses"
$packages = ".venv\Lib\site-packages"
New-Item -ItemType Directory -Force $licenses | Out-Null
Copy-Item LICENSE "$licenses\LED Games.txt"
$games = Get-Content build\games.json -Raw | ConvertFrom-Json
foreach ($game in $games) {
    if (Test-Path "games\$($game.folder)\LICENSE") {
        Copy-Item "games\$($game.folder)\LICENSE" "$licenses\LED $($game.title).txt"
    }
}
$python = uv run python -c "import sys; print(sys.base_prefix)" | Select-Object -Last 1
Copy-Item "$python\LICENSE.txt" "$licenses\Python.txt"
Copy-Item "$packages\pygame\docs\generated\LGPL.txt" "$licenses\pygame-ce.txt"
foreach ($name in "accessible_output2", "libloader", "platform_utils", "numpy", "pywin32", "pyinstaller") {
    $found = Get-Item "$packages\$name-*.dist-info" | Get-ChildItem -Recurse -File |
        Where-Object Name -match "^(license|copying)"
    if (-not $found) { throw "No license found for $name" }
    $found | Get-Content | Set-Content "$licenses\$name.txt"
}

# The menu and every game must pass their self-tests in the compiled program.
$exe = Join-Path $PSScriptRoot "dist\LEDGames\LEDGames.exe"
$reports = Join-Path $PSScriptRoot "build\self-tests"
Remove-Item $reports -Recurse -Force -ErrorAction Ignore
New-Item -ItemType Directory -Force $reports | Out-Null
$tests = @("menu") + $games.folder | ForEach-Object -ThrottleLimit 4 -Parallel {
    $report = Join-Path $using:reports "$_.txt"
    $arguments = @("--self-test", "`"$report`"")
    if ($_ -ne "menu") { $arguments = @("--game", $_) + $arguments }
    $test = Start-Process $using:exe -PassThru -ArgumentList $arguments
    $null = $test.Handle                 # or ExitCode is lost
    if (-not $test.WaitForExit(90000)) { $test.Kill() }
    $test.WaitForExit()
    [pscustomobject]@{ Name = $_; Report = $report
        Passed = $test.ExitCode -eq 0 -and (Test-Path $report) }
}
foreach ($test in $tests | Sort-Object Name) {
    "$($test.Name): $(if ($test.Passed) { 'passed' } else { 'FAILED' })"
    if (-not $test.Passed) { Get-Content $test.Report -ErrorAction Ignore }
}
if ($tests | Where-Object { -not $_.Passed }) { throw "The compiled program failed its self-tests" }

& $iscc /Qp "/DAppVersion=$version" installer.iss
if ($LASTEXITCODE) { throw "Inno Setup failed" }

# Keep only the installer just made, so an old one cannot be shared by mistake.
$installer = Get-Item "dist\LEDGamesSetup-$version.exe"
Get-ChildItem dist -Filter "LEDGamesSetup-*.exe" |
    Where-Object Name -ne $installer.Name | Remove-Item
$installer | Select-Object FullName, Length
