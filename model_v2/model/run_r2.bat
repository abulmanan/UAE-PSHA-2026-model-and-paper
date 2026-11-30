@echo off
rem second-review runs
set OQ=%LOCALAPPDATA%\Programs\OpenQuake Engine
set PATH=%OQ%\python3;%OQ%\python3\Scripts;%PATH%
set NUMBA_CACHE_DIR=%TEMP%\openquake
cd /d "%~dp0"
for %%j in (sens\crust_cut200\job.ini sens\trace_ne\job.ini sens\trace_sw\job.ini job_longperiod_rlzs.ini) do (
echo ===== start %%j >> run_r2_log.txt
python.exe -m openquake.commands engine --run %%j >> run_r2_engine.txt 2>&1
echo ===== end %%j >> run_r2_log.txt
)
echo ALL DONE R2 >> run_r2_log.txt
