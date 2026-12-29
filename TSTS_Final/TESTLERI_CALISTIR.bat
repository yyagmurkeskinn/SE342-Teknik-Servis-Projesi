@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
    python tests\run_tests.py --phase final
) else (
    py tests\run_tests.py --phase final
)
pause
