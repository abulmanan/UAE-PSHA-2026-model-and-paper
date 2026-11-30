@echo off
rem second batch: deaggregation and source contributions (disagg_by_src, ps_grid_spacing = 0)
set OQ=%LOCALAPPDATA%\Programs\OpenQuake Engine
set PATH=%OQ%\python3;%OQ%\python3\Scripts;%PATH%
set NUMBA_CACHE_DIR=%TEMP%\openquake
cd /d "%~dp0"
for %%j in (job_deagg.ini job_srccontrib.ini) do (
  echo ===== start %%j >> run_v2_log.txt
  python.exe -m openquake.commands engine --run %%j >> run_v2_engine.txt 2>&1
  echo ===== end %%j exit !errorlevel! >> run_v2_log.txt
)
echo ALL DONE B >> run_v2_log.txt
