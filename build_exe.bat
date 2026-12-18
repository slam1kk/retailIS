@echo off
pip install pyinstaller
pyinstaller --onefile --windowed --name RetailIS main.py
echo Ready: dist\RetailIS.exe
pause
