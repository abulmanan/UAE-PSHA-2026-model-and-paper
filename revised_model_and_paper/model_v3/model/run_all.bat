@echo off
rem UAE-PSHA-2026, model of 3 December 2026 (after the audit): all hazard runs.
rem Needs the OpenQuake engine 3.26.2 (Windows installer, default location).
rem
rem   1. the sensitivity copies of the model (sens\, not kept in git) are rebuilt
rem   2. the model is checked (scripts\verify_model.py); nothing runs if it fails
rem   3. the jobs run one after the other; progress is in run_all_log.txt, the
rem      engine output in run_all_engine.txt, the calculation ids in
rem      run_all_calcs.txt
rem
rem Run the city job only:   run_all.bat cities
setlocal
set OQ=%LOCALAPPDATA%\Programs\OpenQuake Engine
set PATH=%OQ%\python3;%OQ%\python3\Scripts;%PATH%
set NUMBA_CACHE_DIR=%TEMP%\openquake
set PYTHONIOENCODING=utf8
cd /d "%~dp0"

echo ===== %DATE% %TIME% preparing > run_all_log.txt
python.exe ..\scripts\make_v2_jobs.py >> run_all_log.txt 2>&1 || goto :fail
python.exe ..\scripts\make_review2_jobs.py >> run_all_log.txt 2>&1 || goto :fail
python.exe ..\scripts\verify_model.py . > verify_model_output.txt 2>&1
if errorlevel 1 (
    echo MODEL CHECK FAILED - see verify_model_output.txt >> run_all_log.txt
    echo MODEL CHECK FAILED - see verify_model_output.txt
    exit /b 1
)
echo model check passed >> run_all_log.txt

call :run job.ini
if /i "%~1"=="cities" goto :done
for %%i in (00 01 02 03 04 05 06 07 08 09) do call :run job_grid_%%i.ini
call :run job_longperiod.ini
call :run job_longperiod_rlzs.ini
for %%c in (coupling_low coupling_high fault_mmax_minus fault_mmax_plus no_uae_faults no_faults crust_cut200 trace_ne trace_sw reestimated_rates elhussain_sh09) do call :run sens\%%c\job.ini
call :run job_deagg.ini
:done
python.exe -m openquake.commands engine --lhc > run_all_calcs.txt 2>&1
echo ===== %DATE% %TIME% ALL DONE >> run_all_log.txt
echo ALL DONE - calculation ids are in run_all_calcs.txt
goto :eof

:run
echo ===== %DATE% %TIME% start %~1 >> run_all_log.txt
python.exe -m openquake.commands engine --run %~1 >> run_all_engine.txt 2>&1
if errorlevel 1 echo ***** ERROR in %~1 (see run_all_engine.txt) >> run_all_log.txt
echo ===== %DATE% %TIME% end   %~1 >> run_all_log.txt
goto :eof

:fail
echo PREPARATION FAILED - see run_all_log.txt
exit /b 1
