@echo off
chcp 65001 > nul
echo Запуск web-приложения БД "Библиотека" (ЛР 7, Вариант 17)...
py -3.11 app.py
if errorlevel 1 (
    python app.py
)
pause
