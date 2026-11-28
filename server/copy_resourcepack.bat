@echo off
cd /d "%~dp0"
set RP=%APPDATA%\.minecraft\resourcepacks
if exist "..\..\vfx-server\plugins\BetterModel\build.zip" (
    copy /Y "..\..\vfx-server\plugins\BetterModel\build.zip" "%RP%\VFX_Models.zip" >nul
    if errorlevel 1 (echo BetterModel pack copy failed. & pause & exit /b 1)
    echo Copied BetterModel pack from vfx-server
    goto done
)
if exist "plugins\BetterModel\build.zip" (copy /Y "plugins\BetterModel\build.zip" "%RP%\VFX_Models.zip" >nul & echo Copied BetterModel pack to resourcepacks\VFX_Models.zip & goto done)
if exist "BetterModel\build.zip" (copy /Y "BetterModel\build.zip" "%RP%\VFX_Models.zip" >nul & echo Copied BetterModel pack to resourcepacks\VFX_Models.zip & goto done)
for %%f in ("plugins\ModelEngine\*.zip") do (copy /Y "%%f" "%RP%\VFX_Models.zip" >nul & echo Copied ModelEngine pack & goto done)
echo Resource pack zip not found. Run "bettermodel reload" first.
:done
if exist "resourcepack\VFX_Glow\pack.mcmeta" (robocopy "resourcepack\VFX_Glow" "%RP%\VFX_Glow_HQ" /MIR /NFL /NDL /NJH /NJS >nul & echo Copied glow pack to resourcepacks\VFX_Glow_HQ folder)
pause
