@echo off
rem Stop MindServer, ComfyUI (port 8188), the music worker (8287), latentexplore and NInfer (stop-ninfer.bat: Windows server and WSL distro),
rem then close the service windows left at "Press any key" (matched by their launcher .bat, not by title).
setlocal
set "HERE=%~dp0"
set "PY=%HERE%helper\.venv\Scripts\python.exe"
echo Stopping MindServer (port 8286), ComfyUI (port 8188) and the music worker (port 8287)...
powershell -NoProfile -Command "foreach ($p in 8286, 8188, 8287) { Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue } }"
echo Closing latentexplore (Random AI Prompt Local)...
taskkill /IM "Random AI Prompt Local.exe" /T /F >nul 2>&1
call "H:\Ninfer Qwen\stop-ninfer.bat"
if exist "%PY%" (
    timeout /t 1 /nobreak >nul
    pushd "%HERE%helper"
    "%PY%" -m mindserver.services closewin
    popd
)
endlocal
