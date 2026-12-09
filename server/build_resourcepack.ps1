# UMVFX unified client resource pack
#  - BetterModel build.zip (models, keeps its overlay pack.mcmeta) + resourcepack\VFX_Glow (flash glyph, first-person arm)
#  - + resourcepack\UMVFX_Atmosphere (vanilla core shaders: fog haze, sky, plant sway, water ripple, warm light,
#      Fabulous-only bloom/grade/vignette). Skip it with:  set UMVFX_NO_ATMOS=1
#  - output: %APPDATA%\.minecraft\resourcepacks\UMVFX  (folder pack: can be refreshed while the game runs, then F3+T)
#  - old split packs (VFX_Models*.zip, VFX_Glow*, build.zip) are moved to resourcepacks_old\ (not deleted)
#  - if Minecraft is closed, options.txt is switched to use file/UMVFX
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$mc = Join-Path $env:APPDATA '.minecraft'
$rp = Join-Path $mc 'resourcepacks'
$out = Join-Path $rp 'UMVFX'

$bm = @((Join-Path $here '..\..\vfx-server\plugins\BetterModel\build.zip'),
        (Join-Path $here 'plugins\BetterModel\build.zip')) | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $bm) { throw 'BetterModel build.zip not found. Run "bettermodel reload" on the server first.' }
$glow = Join-Path $here 'resourcepack\VFX_Glow'

$tmp = Join-Path $env:TEMP 'umvfx_pack_build'
if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
Expand-Archive -LiteralPath $bm -DestinationPath $tmp -Force
if (Test-Path (Join-Path $glow 'assets')) {
    Copy-Item (Join-Path $glow 'assets') $tmp -Recurse -Force
}
$atmos = Join-Path $here 'resourcepack\UMVFX_Atmosphere'
if (-not $env:UMVFX_NO_ATMOS -and (Test-Path (Join-Path $atmos 'assets'))) {
    Copy-Item (Join-Path $atmos 'assets') $tmp -Recurse -Force
}
$metaPath = Join-Path $tmp 'pack.mcmeta'
$meta = Get-Content -LiteralPath $metaPath -Raw | ConvertFrom-Json
$meta.pack.description = 'UMVFX | BetterModel + Glow + Atmosphere shaders | 1.21.4'
[IO.File]::WriteAllText($metaPath, ($meta | ConvertTo-Json -Depth 10 -Compress), (New-Object Text.UTF8Encoding $false))

New-Item -ItemType Directory -Force $rp | Out-Null
robocopy $tmp $out /MIR /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy failed ($LASTEXITCODE)" }
Remove-Item $tmp -Recurse -Force
Write-Host "Built unified pack: $out"

# move old split packs aside
$old = Join-Path $mc 'resourcepacks_old'
$oldNames = Get-ChildItem -LiteralPath $rp | Where-Object { $_.Name -ne 'UMVFX' -and ($_.Name -like 'VFX_Models*' -or $_.Name -like 'VFX_Glow*' -or $_.Name -eq 'build.zip') } | ForEach-Object Name
foreach ($name in $oldNames) {
    $p = Join-Path $rp $name
    if (Test-Path -LiteralPath $p) {
        New-Item -ItemType Directory -Force $old | Out-Null
        try {
            $dest = Join-Path $old $name
            if (Test-Path -LiteralPath $dest) { Remove-Item -LiteralPath $dest -Recurse -Force }
            Move-Item -LiteralPath $p $dest
            Write-Host "Moved old pack to resourcepacks_old: $name"
        } catch { Write-Warning "Could not move $name (game is using it). Close Minecraft and run again." }
    }
}

# switch options.txt to the unified pack when the game is closed
$opt = Join-Path $mc 'options.txt'
if ((Test-Path $opt) -and -not (Get-Process javaw -ErrorAction SilentlyContinue)) {
    $lines = Get-Content -LiteralPath $opt -Encoding UTF8
    $lines = $lines | ForEach-Object {
        if ($_ -like 'resourcePacks:*') { 'resourcePacks:["vanilla","file/UMVFX"]' }
        elseif ($_ -like 'incompatibleResourcePacks:*') { 'incompatibleResourcePacks:[]' }
        else { $_ }
    }
    [IO.File]::WriteAllLines($opt, $lines, (New-Object Text.UTF8Encoding $false))
    Write-Host 'options.txt now uses file/UMVFX'
} else {
    Write-Host 'Minecraft is running: enable UMVFX in Options > Resource Packs (or just press F3+T if already enabled).'
}
