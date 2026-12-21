@echo off
echo ============================================
echo   Shihui demo reset : #22 back to "delivered"
echo ============================================
echo.
echo [1/2] copying reset-demo.sql into mysql container ...
docker cp "%~dp0reset-demo.sql" school-mysql:/tmp/reset-demo.sql
if errorlevel 1 goto fail
echo [2/2] running reset ...
echo.
docker exec school-mysql sh -c "mysql -uroot -proot123456 -D school_lost_found --default-character-set=utf8mb4 < /tmp/reset-demo.sql"
echo.
echo ============================================
echo   Expect the last line above:  6    1    0
echo   (item_status=6, hand_in_status=1, claims=0)
echo   Then open  http://localhost/point-admin
echo ============================================
echo.
pause
exit /b 0

:fail
echo.
echo [X] copy failed. Keep this .cmd in the same folder as reset-demo.sql.
echo     Also check Docker Desktop is running.
echo.
pause
exit /b 1