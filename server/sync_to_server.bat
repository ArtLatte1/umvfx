@echo off
rem 저장소의 vfx 스킬·몹·모델과 VFX_Glow 리소스팩을 테스트 서버(..\..\vfx-server)로 복사합니다.
rem 복사 후 서버 콘솔에서: bettermodel reload  ->  mm reload
cd /d "%~dp0"
set SRV=%~dp0..\..\vfx-server
if not exist "%SRV%\plugins" (echo vfx-server not found: %SRV% & pause & exit /b 1)
copy /Y "plugins\MythicMobs\Skills\vfx_*.yml" "%SRV%\plugins\MythicMobs\Skills\" >nul
copy /Y "plugins\MythicMobs\Mobs\vfx_*.yml" "%SRV%\plugins\MythicMobs\Mobs\" >nul
if not exist "%SRV%\plugins\MythicMobs\Items\" mkdir "%SRV%\plugins\MythicMobs\Items"
if exist "plugins\MythicMobs\Items\vfx_*.yml" copy /Y "plugins\MythicMobs\Items\vfx_*.yml" "%SRV%\plugins\MythicMobs\Items\" >nul
copy /Y "plugins\BetterModel\models\*.bbmodel" "%SRV%\plugins\BetterModel\models\" >nul
if exist "plugins_custom\*.jar" copy /Y "plugins_custom\*.jar" "%SRV%\plugins\" >nul
if exist "resourcepack\VFX_Glow" robocopy "resourcepack\VFX_Glow" "%SRV%\resourcepack\VFX_Glow" /MIR /NFL /NDL /NJH /NJS >nul
echo Synced to %SRV%
echo Next: server console - bettermodel reload, mm reload, then run copy_resourcepack.bat
pause
