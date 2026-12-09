@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
title 文件关联动态注册工具

rem ============================================================
rem  用法:
rem    RegisterFileAssoc.bat "C:\Path\App.exe" [.ext1 .ext2 ...]
rem
rem  - 参数1: 要关联的 exe 完整路径(必填), 也可直接把 exe 拖到本文件上
rem  - 参数2+: 要关联的扩展名(可选, 默认 .md), 带不带点都行
rem  - 只写入当前用户 HKCU\Software\Classes, 无需管理员权限
rem  例子:
rem    RegisterFileAssoc.bat "E:\Develop\Nomo\nomo.exe"
rem    RegisterFileAssoc.bat "E:\Develop\Typora\Typora.exe" .md .markdown
rem ============================================================

if "%~1"=="" goto :usage

set "EXE=%~1"
if /i not "%~x1"==".exe" goto :badexe
if not exist "%EXE%" goto :badexe

for %%F in ("%EXE%") do (
    set "EXEFULL=%%~fF"
    set "EXENAME=%%~nF"
)

rem 由 exe 文件名生成 ProgID, 去掉空格和点后加 File 后缀
set "PROGID=!EXENAME: =!"
set "PROGID=!PROGID:.=!"
set "PROGID=!PROGID!File"

rem 收集扩展名参数, 没传则默认 .md
set "EXTLIST="
shift
:collect
if "%~1"=="" goto :collected
set "EXT=%~1"
if not "!EXT:~0,1!"=="." set "EXT=.!EXT!"
if defined EXTLIST (set "EXTLIST=!EXTLIST! !EXT!") else set "EXTLIST=!EXT!"
shift
goto :collect

:collected
if "!EXTLIST!"=="" set "EXTLIST=.md"

set "CLASSES=HKCU\Software\Classes"
set "ICON=\"%EXEFULL%\",0"
set "OPENCMD=\"%EXEFULL%\" \"%%1\""

echo.
echo 程序路径 : %EXEFULL%
echo 关联类型 : %PROGID%
echo 扩展名   : %EXTLIST%
echo.

rem 注册 ProgID: 描述 / 图标 / 打开命令
reg add "%CLASSES%\%PROGID%" /ve /t REG_SZ /d "%EXENAME% Document" /f >nul
if errorlevel 1 goto :fail
reg add "%CLASSES%\%PROGID%\DefaultIcon" /ve /t REG_SZ /d "%ICON%" /f >nul
if errorlevel 1 goto :fail
reg add "%CLASSES%\%PROGID%\shell\open\command" /ve /t REG_SZ /d "%OPENCMD%" /f >nul
if errorlevel 1 goto :fail

rem 逐个扩展名建立关联
for %%E in (%EXTLIST%) do (
    set "EXTKEY=%CLASSES%\%%~E"
    reg add "!EXTKEY!" /ve /t REG_SZ /d "!PROGID!" /f >nul
    reg add "!EXTKEY!\OpenWithProgids" /v "!PROGID!" /t REG_NONE /d "" /f >nul
    reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\%%~E\UserChoice" /f >nul 2>&1
    echo [OK] %%~E --^> !PROGID!
)

rem 刷新资源管理器图标与关联缓存
ie4uinit.exe -show >nul 2>&1

echo.
echo 注册完成。
echo 若某个扩展名仍用旧程序打开, 右键该文件 - 打开方式 - 选择其他应用 - 勾选"始终使用"。
echo.
pause
exit /b 0

:badexe
echo.
echo [错误] 参数无效: %~1
echo        请传入存在的 .exe 完整路径, 例如:
echo        RegisterFileAssoc.bat "C:\Program Files\Notepad++\notepad++.exe" .txt .log
echo.
pause
exit /b 1

:fail
echo.
echo [错误] 写入注册表失败, 请检查路径是否正确。
echo.
pause
exit /b 1

:usage
echo.
echo 文件关联动态注册工具
echo.
echo 用法:
echo   RegisterFileAssoc.bat "exe完整路径" [扩展名1 扩展名2 ...]
echo.
echo 示例:
echo   RegisterFileAssoc.bat "E:\Develop\Typora\Typora.exe"
echo   RegisterFileAssoc.bat "E:\Develop\Typora\Typora.exe" .md .markdown .mdown
echo.
echo 说明:
echo   - 不填扩展名时默认关联 .md
echo   - 只写当前用户注册表, 不需要管理员权限
echo   - 也可以直接把 exe 文件拖到本 bat 上
echo.
pause
exit /b 1
