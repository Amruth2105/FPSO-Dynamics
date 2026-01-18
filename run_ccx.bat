@echo off
set PAGER=cat
set "PATH=C:\Program Files (x86)\bConverged\CalculiX\bin;%PATH%"
echo Starting CCX with DLL path added...
cd /d "c:\Users\amrut\OneDrive - The University of Manchester\Research\calculix_fpso_dynamics\solver"
"C:\Program Files (x86)\bConverged\CalculiX\ccx\ccx.exe" -i fpso_coupled_analysis
if %errorlevel% neq 0 (
    echo CCX failed with error level %errorlevel%
) else (
    echo CCX completed successfully.
)
pause
