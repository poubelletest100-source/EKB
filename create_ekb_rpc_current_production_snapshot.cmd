@echo off
setlocal
cd /d "%~dp0"
python create_ekb_rpc_current_production_snapshot.py
if errorlevel 1 (
  echo.
  echo SNAPSHOT FAILED - no ZIP should be trusted.
  exit /b 1
)
echo.
echo Snapshot complete.
endlocal
