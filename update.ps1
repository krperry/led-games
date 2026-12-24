# Gets the latest of every game in games.json from GitHub, into games\.
# That folder is only for this. It is never committed, and your own working
# copies of the games are not touched.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$list = Get-Content games.json -Raw | ConvertFrom-Json
New-Item -ItemType Directory -Force games | Out-Null

$results = $list | ForEach-Object -ThrottleLimit 6 -Parallel {
    $target = Join-Path $using:PSScriptRoot "games\$($_.folder)"
    if (Test-Path $target) {
        $output = git -C $target remote set-url origin $_.repo 2>&1
        $output = git -C $target pull --quiet --ff-only 2>&1
    } else {
        $output = git clone --quiet $_.repo $target 2>&1
    }
    $failed = $LASTEXITCODE -ne 0
    $version = $commit = ""
    if (-not $failed) {
        if (git -C $target status --porcelain) {
            $failed, $output = $true, "It has changes that are not on GitHub"
        }
        $version = (Select-String -Path "$target\pyproject.toml" -Pattern '^version = "(.+)"').Matches[0].Groups[1].Value
        $commit = git -C $target log -1 --format="%h %s"
    }
    [pscustomobject]@{ Title = $_.title; Version = $version; Latest = $commit
        Failed = $failed; Output = "$output" }
}
$results | Sort-Object Title | ForEach-Object {
    if ($_.Failed) { "$($_.Title): FAILED. $($_.Output)" }
    else { "$($_.Title) $($_.Version): $($_.Latest)" }
}
if ($results | Where-Object Failed) { throw "Not every game could be updated" }

# Point out new games that nobody has added to the menu yet.
if (Get-Command gh -ErrorAction SilentlyContinue) {
    $names = gh repo list krperry --limit 1000 --json name --jq ".[].name" 2>$null
    $names | Where-Object { $_ -like "led-*" -and $_ -ne "led-games" -and $_ -notin $list.folder } |
        ForEach-Object { "Not in the menu yet: $_. To add it, put it in games.json." }
}
$global:LASTEXITCODE = 0
