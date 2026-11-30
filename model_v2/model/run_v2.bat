@echo off
rem v2 runs, in this order; one line per finished job in run_v2_log.txt
set OQ=%LOCALAPPDATA%\Programs\OpenQuake Engine
set PATH=%OQ%\python3;%OQ%\python3\Scripts;%PATH%
set NUMBA_CACHE_DIR=%TEMP%\openquake
cd /d "%~dp0"
call :run job.ini
for %%i in (00 01 02 03 04 05 06 07 08 09) do call :run job_grid_%%i.ini
call :run job_srccontrib.ini
call :run job_longperiod.ini
for %%c in (coupling_low coupling_high fault_mmax_minus fault_mmax_plus) do call :run sens\%%c\job.ini
call :run job_deagg.ini
echo ALL DONE >> run_v2_log.txt
goto :eof
:run
echo ===== start %~1 >> run_v2_log.txt
python.exe -m openquake.commands engine --run %~1 >> run_v2_engine.txt 2>&1
echo ===== end %~1 exit %errorlevel% >> run_v2_log.txt
goto :eof
