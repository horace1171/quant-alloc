@echo off
rem One-click setup for the OTHER machine (e.g. Z790): clone repo, set git identity, set page stamp label.
rem Usage: just double-click, or run from cmd. Requires git + python on PATH.
setlocal
for /f "delims=" %%i in ('hostname') do set "HN=%%i"
if not exist "%USERPROFILE%\quant-alloc" (
  git clone https://github.com/horace1171/quant-alloc.git "%USERPROFILE%\quant-alloc" || goto :err
)
cd /d "%USERPROFILE%\quant-alloc"
git config user.name "horace-%HN%"
git config user.email "horace1171@users.noreply.github.com"
> "scripts\host_label.txt" echo %HN%
echo.
echo DONE. This machine is labeled: %HN%
echo.
echo Workflow after editing rules:
echo   python scripts\fetch_prices.py
echo   python scripts\backtest.py
echo   python scripts\build_page.py
echo   git add -A ^&^& git commit -m "describe change" ^&^& git push
echo.
echo NOTE: do not hand-edit index.html (it gets regenerated).
pause
exit /b 0
:err
echo Setup failed - check network connection and that git is installed.
pause
exit /b 1