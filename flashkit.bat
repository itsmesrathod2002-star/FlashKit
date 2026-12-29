@echo off
title FlashKit
if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" "%~dp0mtk.py" %*
) else (
    python "%~dp0mtk.py" %*
)
