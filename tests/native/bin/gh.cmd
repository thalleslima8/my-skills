@echo off
rem Simulated GitHub CLI for native fixtures (see ..\README.md). Not GitHub.
setlocal
if not defined GH_STUB_PYTHON set "GH_STUB_PYTHON=python"
"%GH_STUB_PYTHON%" "%~dp0..\gh_stub.py" %*
exit /b %ERRORLEVEL%
