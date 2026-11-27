@echo off
cd /d "%~dp0"
set FOUND=
for %%f in ("plugins\ModelEngine\*.zip") do (copy /Y "%%f" "%APPDATA%\.minecraft\resourcepacks\VFX_ModelEngine.zip" >nul & set FOUND=1)
if defined FOUND (echo Copied to resourcepacks\VFX_ModelEngine.zip) else (echo ModelEngine resource pack zip not found. Run "meg reload" in the server first.)
pause
