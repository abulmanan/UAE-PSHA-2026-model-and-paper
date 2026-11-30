@echo off
set OQ=%LOCALAPPDATA%\Programs\OpenQuake Engine
set PATH=%OQ%\python3;%OQ%\python3\Scripts;%PATH%
set NUMBA_CACHE_DIR=%TEMP%\openquake
cd /d "%~dp0"
for %%c in (fault_mmax_minus fault_mmax_plus) do (
echo ===== start %%c >> run_v3_log.txt
python.exe -m openquake.commands engine --run sens\%%c\job.ini >> run_v3_engine.txt 2>&1
echo ===== end %%c >> run_v3_log.txt
)
echo ALL DONE V3B >> run_v3_log.txt
