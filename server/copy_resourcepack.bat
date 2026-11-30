@echo off
rem UMVFX 통합 리소스팩 하나로 만들기 (BetterModel 모델 + VFX_Glow) -> resourcepacks\UMVFX
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build_resourcepack.ps1"
if errorlevel 1 (echo Resource pack build failed. & pause & exit /b 1)
pause
