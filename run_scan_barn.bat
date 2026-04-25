@echo off
cd /d c:\EricsPlayground\AmuletScanner
call amulet_env\Scripts\activate.bat

python scan_barn.py "C:\EricsPlayground\TemporaryWorldFiles\jJ3haMvtDPs=" ^
    --coords "C:\EricsPlayground\sorter_csv\chest_coords.csv" ^
    --out "C:\EricsPlayground\sorter_csv\actual_inventory.csv"

echo.
pause
