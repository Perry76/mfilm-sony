@echo off
rem M-Film Darkroom: starts the page on this computer and opens it in the browser.
rem Close this window to stop the darkroom.
title M-Film Darkroom
cd /d "%~dp0app"
python server.py %*
if errorlevel 1 pause
