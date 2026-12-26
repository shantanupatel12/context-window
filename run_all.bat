@echo off
cd /d "%~dp0"
if not exist .venv python -m venv .venv
set PY=.venv\Scripts\python.exe
%PY% -m pip install -q -r requirements.txt || goto failed
%PY% -m pytest -q || goto failed
for %%t in (task1_accounting task2_window task3_summary task4_overflow task5_quality guardrails) do (
  echo.
  echo ===== %%t =====
  %PY% -m src.%%t.run || goto failed
)
%PY% -m src.guardrails.secrets_check || goto failed
echo.
echo ALL CHECKS PASSED
pause
exit /b 0
:failed
echo.
echo FAILED - copy the error above and send it
pause
exit /b 1
