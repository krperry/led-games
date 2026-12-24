# Tests and builds LED Games with the latest games, then publishes
# the installer on GitHub. First set the new version in menu.py and pyproject.toml, describe it in
# CHANGELOG.md, then commit and push.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$version = (Select-String -Path pyproject.toml -Pattern '^version = "(.+)"').Matches[0].Groups[1].Value
$tag = "v$version"

if (git status --porcelain --untracked-files=no) { throw "Commit your changes first" }
git fetch --quiet --tags origin
if ($LASTEXITCODE) { throw "Could not reach GitHub" }
$commit = git rev-parse HEAD
if ($commit -ne (git rev-parse origin/main)) { throw "Push your commits to main first" }
if (git tag --list $tag) { throw "$tag is already released. Set a new version first" }

# The notes are this version's part of the changelog.
$changes = Get-Content CHANGELOG.md -Raw
$part = [regex]::Match($changes, "(?ms)^## $([regex]::Escape($version))\b[^\n]*\n(.*?)(?=^## |\z)")
if (-not $part.Success) { throw "CHANGELOG.md says nothing about $version" }
New-Item -ItemType Directory -Force build | Out-Null
$notes = Join-Path $PSScriptRoot "build\release-notes.md"

uv run pytest -q tests
if ($LASTEXITCODE) { throw "The tests failed" }
& "$PSScriptRoot\build.ps1"

# Say which version of each game is inside.
$inside = foreach ($game in Get-Content games.json -Raw | ConvertFrom-Json) {
    $number = (Select-String -Path "games\$($game.folder)\pyproject.toml" -Pattern '^version = "(.+)"').Matches[0].Groups[1].Value
    "- $($game.title) $number"
}

$installer = "dist\LEDGamesSetup-$version.exe"
@"
$($part.Groups[1].Value.Trim())

The games inside:

$($inside -join "`n")

To install, download and run ``LEDGamesSetup-$version.exe``. It needs
Windows 10 or later, but no administrator password and no Python. The
installer is not signed, so Windows may warn about it. If it does, choose More
info, then Run anyway.
"@ | Set-Content $notes
gh release create $tag $installer --target $commit --title "LED Games $version" --notes-file $notes
if ($LASTEXITCODE) { throw "GitHub did not accept the release" }
