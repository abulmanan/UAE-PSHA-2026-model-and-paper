@echo off
rem final model: Sawires catalogue only, published zone parameters, corrected
rem completeness, UAE faults in all crustal models
set OQ=%LOCALAPPDATA%\Programs\OpenQuake Engine
set PATH=%OQ%\python3;%OQ%\python3\Scripts;%PATH%
set NUMBA_CACHE_DIR=%TEMP%\openquake
cd /d "%~dp0"
call :run job.ini
for %%i in (00 01 02 03 04 05 06 07 08 09) do call :run job_grid_%%i.ini
call :run job_longperiod.ini
call :run job_longperiod_rlzs.ini
for %%c in (coupling_low coupling_high fault_mmax_minus fault_mmax_plus no_uae_faults no_faults crust_cut200 trace_ne trace_sw reestimated_rates elhussain_sh09) do call :run sens\%%c\job.ini
call :run job_deagg.ini
echo ALL DONE FINAL >> run_final_log.txt
goto :eof
:run
echo ===== start %~1 >> run_final_log.txt
python.exe -m openquake.commands engine --run %~1 >> run_final_engine.txt 2>&1
echo ===== end %~1 >> run_final_log.txt
goto :eof
