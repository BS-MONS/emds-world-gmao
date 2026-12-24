param(
    [switch]$SkipFrontendBuild
)

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$frontend = Join-Path $root "frontend"
$release = Join-Path $root "desktop-app-mode"
$appDir = Join-Path $release "EMDS World"
$profileDir = Join-Path $release "Edge Profile"
$shortcutPath = Join-Path $release "EMDS World.lnk"
$cmdPath = Join-Path $release "Open EMDS World.cmd"

if (-not $SkipFrontendBuild) {
    Push-Location $frontend
    try {
        npm run build
    }
    finally {
        Pop-Location
    }
}

New-Item -ItemType Directory -Force -Path $appDir | Out-Null
New-Item -ItemType Directory -Force -Path $profileDir | Out-Null
Copy-Item -Path (Join-Path $frontend "dist\*") -Destination $appDir -Recurse -Force

$indexFile = Join-Path $appDir "index.html"
$indexHtml = Get-Content -Raw -Path $indexFile
$scriptMatch = [regex]::Match($indexHtml, '<script type="module" crossorigin src="\./([^"]+)"></script>')
$styleMatch = [regex]::Match($indexHtml, '<link rel="stylesheet" crossorigin href="\./([^"]+)">')

if (-not $scriptMatch.Success -or -not $styleMatch.Success) {
    throw "Could not inline the app assets."
}

$scriptPath = Join-Path $appDir ($scriptMatch.Groups[1].Value -replace '/', '\')
$stylePath = Join-Path $appDir ($styleMatch.Groups[1].Value -replace '/', '\')
$scriptContent = Get-Content -Raw -Path $scriptPath
$styleContent = Get-Content -Raw -Path $stylePath

$indexHtml = $indexHtml.Replace($styleMatch.Value, "<style>`n$styleContent`n</style>")
$indexHtml = $indexHtml.Replace($scriptMatch.Value, "<script>`n$scriptContent`n</script>")
$indexHtml = $indexHtml -replace '<link rel="manifest" href="\./manifest\.webmanifest" />', ''
Set-Content -Path $indexFile -Value $indexHtml -Encoding UTF8

$edgeCandidates = @(
    (Get-Command "msedge.exe" -ErrorAction SilentlyContinue).Source,
    "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "C:\Program Files\Google\Chrome\Application\chrome.exe",
    "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
) | Where-Object { $_ -and (Test-Path $_) }

if (-not $edgeCandidates) {
    throw "Microsoft Edge or Google Chrome was not found."
}

$browser = $edgeCandidates[0]
$indexPath = (Join-Path $appDir "index.html").Replace("\", "/")
$appUrl = "file:///$indexPath"
$arguments = "--app=`"$appUrl`" --user-data-dir=`"$profileDir`" --no-first-run --disable-default-apps"

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $browser
$shortcut.Arguments = $arguments
$shortcut.WorkingDirectory = $release
$shortcut.IconLocation = "$browser,0"
$shortcut.Save()

$cmdLines = @(
    "@echo off",
    "start `"EMDS World`" `"$browser`" $arguments"
)
Set-Content -Path $cmdPath -Value $cmdLines -Encoding ASCII

Write-Host ""
Write-Host "Ready:"
Write-Host "  $shortcutPath"
Write-Host ""
Write-Host "Double-click EMDS World.lnk to run the app-mode version."
