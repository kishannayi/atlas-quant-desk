@echo off
cd /d "%~dp0"
echo Start MetaTrader 5 and log into your broker first.
echo If your Gold symbol is GOLD or XAUUSDm, edit --gold below.
python live_server.py --gold XAUUSD --allow-github
pause
