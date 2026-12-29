@echo off
cd /d "%~dp0"
if exist "..\..\.venv\Scripts\pyside6-uic.exe" (
    "..\..\.venv\Scripts\pyside6-uic.exe" qc_main.ui -o qc_main_ui.py
    "..\..\.venv\Scripts\pyside6-uic.exe" qc_serial_dialog.ui -o qc_serial_dialog_ui.py
) else (
    pyside6-uic qc_main.ui -o qc_main_ui.py
    pyside6-uic qc_serial_dialog.ui -o qc_serial_dialog_ui.py
)
echo Compiled qc_main.ui and qc_serial_dialog.ui
