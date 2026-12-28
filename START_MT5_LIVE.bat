@echo off
setlocal
cd /d "%~dp0"
echo Atlas Quant Desk - read-only MT5 live connector
echo Open MetaTrader 5 and make sure your broker is connected.
echo Gold and Forex symbols are detected automatically if unambiguous.
echo No trades will be placed.
where py >nul 2>nul
if errorlevel 1 goto python
py -3 -c "import MetaTrader5" >nul 2>nul
if errorlevel 1 goto python
py -3 live_server.py --allow-github %*
goto end
:python
where python >nul 2>nul
if errorlevel 1 goto missing
python -c "import MetaTrader5" >nul 2>nul
if errorlevel 1 goto missing
python live_server.py --allow-github %*
goto end
:missing
echo Could not find Python with the MetaTrader5 package.
echo Open your existing MT5 Python environment and run:
echo python live_server.py --allow-github
echo Nothing was installed or changed.
:end
pause
