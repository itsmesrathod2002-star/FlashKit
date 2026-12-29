@echo off
title FlashKit Log
if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" "%~dp0mtk_gui.py"
) else (
    python "%~dp0mtk_gui.py"
)
