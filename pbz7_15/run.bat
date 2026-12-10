@echo off
chcp 65001 > nul
echo Запуск web-приложения АСУ "Склад товаров" (ЛР 7, Вариант 15)...
py -3.11 app.py
if errorlevel 1 (
    python app.py
)
pause
