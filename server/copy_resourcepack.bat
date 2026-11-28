@echo off
cd /d "%~dp0"
set RP=%APPDATA%\.minecraft\resourcepacks
if exist "plugins\BetterModel\build.zip" (copy /Y "plugins\BetterModel\build.zip" "%RP%\VFX_Models.zip" >nul & echo Copied BetterModel pack to resourcepacks\VFX_Models.zip & goto done)
if exist "BetterModel\build.zip" (copy /Y "BetterModel\build.zip" "%RP%\VFX_Models.zip" >nul & echo Copied BetterModel pack to resourcepacks\VFX_Models.zip & goto done)
for %%f in ("plugins\ModelEngine\*.zip") do (copy /Y "%%f" "%RP%\VFX_Models.zip" >nul & echo Copied ModelEngine pack & goto done)
echo Resource pack zip not found. Run "bettermodel reload" first.
:done
if exist "resourcepack\VFX_Glow\pack.mcmeta" (powershell -NoProfile -Command "Compress-Archive -Path 'resourcepack\VFX_Glow\*' -DestinationPath \"$env:RP\VFX_Glow.zip\" -Force" & echo Copied glow pack to resourcepacks\VFX_Glow.zip)
pause
