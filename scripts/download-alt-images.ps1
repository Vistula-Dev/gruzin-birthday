$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $PSScriptRoot
$catalogPath = Join-Path $projectRoot 'src/data/entries.json'
$outputDir = Join-Path $projectRoot '.image-alt-downloads'
$catalog = Get-Content -Raw -Encoding UTF8 $catalogPath | ConvertFrom-Json
New-Item -ItemType Directory -Force $outputDir | Out-Null

$failed = 0
$downloaded = 0
foreach ($day in $catalog.PSObject.Properties) {
    $entries = @($day.Value)
    for ($i = 0; $i -lt $entries.Count; $i++) {
        $url = $entries[$i].imageUrl
        if (-not $url) { continue }

        try {
            $ext = '.jpg'
            if ($url -match '(?i)\.(jpe?g|png|webp|gif)(?:[?#]|$)') { $ext = "." + $Matches[1] }
            $path = Join-Path $outputDir "$($day.Name)-$i$ext"
            Invoke-WebRequest -Uri $url -OutFile $path -UseBasicParsing -TimeoutSec 30
            $downloaded++
            Write-Host "OK: $path"
        } catch {
            $failed++
            Write-Warning "Nie udalo sie pobrac $($day.Name)[$i]: $url ($($_.Exception.Message))"
        }
    }
}

Write-Host "Pobrano: $downloaded; bledy: $failed"
if ($failed -gt 0) { exit 1 }
