@echo off
setlocal
cd /d "%~dp0"
title Tourism Data Analysis System

where python >nul 2>&1
if not errorlevel 1 goto run_python

where py >nul 2>&1
if not errorlevel 1 goto run_py

goto no_python

:run_python
python tourism_analysis\run.py
goto done

:run_py
py -3 tourism_analysis\run.py
goto done

:no_python
echo.
echo   [ERROR] Python not found.
echo.
echo   1. Install Python 3.10 or newer from python.org
echo   2. During setup, check "Add python.exe to PATH"
echo   3. Then double-click this file again.
echo.
pause
exit /b 1

:done
if not errorlevel 1 goto end
echo.
echo   The program ended with an error. See the message above.
pause

:end
