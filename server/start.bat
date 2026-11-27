@echo off
cd /d "%~dp0"
set JAVA="%LOCALAPPDATA%\Packages\Microsoft.4297127D64EC6_8wekyb3d8bbwe\LocalCache\Local\runtime\java-runtime-delta\windows-x64\java-runtime-delta\bin\java.exe"
%JAVA% -Xms2G -Xmx4G -jar paper-1.21.4-232.jar nogui
pause
