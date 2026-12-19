@echo off
REM Windows backup: edit PGPASSWORD / DB name below, schedule with Task Scheduler (daily).
set PGPASSWORD=CHANGE_ME
set DB=your_db
set OUT=%~dp0..\backups
if not exist "%OUT%" mkdir "%OUT%"
for /f "tokens=1-3 delims=/- " %%a in ("%date%") do set STAMP=%%c%%b%%a
pg_dump -U postgres -h localhost -F c -f "%OUT%\db-%STAMP%.dump" %DB%
powershell -NoProfile -Command "Get-ChildItem '%OUT%' -Filter *.dump | Where-Object LastWriteTime -lt (Get-Date).AddDays(-14) | Remove-Item"
echo Backup written to %OUT%
