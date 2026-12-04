@echo off
setlocal EnableDelayedExpansion
title Forgotten Fronts - Uninstaller

set "PACK_DIR=%~dp0"
set "GAME_DIR=%~1"
set "NON_INTERACTIVE=0"
if not "%GAME_DIR%"=="" (
    set "NON_INTERACTIVE=1"
    set "GAME_DIR=!GAME_DIR:"=!"
)

if "%NON_INTERACTIVE%"=="1" goto :validate_uninstall

set /a FOUND_COUNT=0
if exist "%CD%\sudtest.ini" (
    set /a FOUND_COUNT+=1
    set "CAND_!FOUND_COUNT!=%CD%"
)
for %%D in (C D E F G H I J K L M N O P Q R S T U V W X Y Z) do (
    if exist "%%D:\" (
        for %%P in (
            "%%D:\GOG Games\Sudden Strike Resource War"
            "%%D:\Games\Sudden Strike Resource War"
            "%%D:\Sudden Strike Resource War"
            "%%D:\Program Files (x86)\GOG Galaxy\Games\Sudden Strike Resource War"
            "%%D:\Program Files\GOG Galaxy\Games\Sudden Strike Resource War"
            "%%D:\Program Files (x86)\Steam\steamapps\common\Sudden Strike Resource War"
        ) do (
            if exist "%%~P\sudtest.ini" (
                set "DUP=0"
                for /L %%I in (1,1,!FOUND_COUNT!) do (
                    if /I "!CAND_%%I!"=="%%~P" set "DUP=1"
                )
                if "!DUP!"=="0" (
                    set /a FOUND_COUNT+=1
                    set "CAND_!FOUND_COUNT!=%%~P"
                )
            )
        )
    )
)

if !FOUND_COUNT! GTR 0 (
    echo Detected game installations:
    for /L %%I in (1,1,!FOUND_COUNT!) do echo   [%%I] !CAND_%%I!
    echo   [P] Type or paste a custom folder path
    set "USER_CHOICE="
    set /p "USER_CHOICE=Select [1-!FOUND_COUNT!] or [P]ath ^(Press Enter for [1]^): "
    if "!USER_CHOICE!"=="" set "USER_CHOICE=1"
    if /I "!USER_CHOICE!"=="P" (
        set /p "GAME_DIR=Enter path to your Sudden Strike Resource War folder: "
    ) else (
        for /L %%I in (1,1,!FOUND_COUNT!) do if "!USER_CHOICE!"=="%%I" set "GAME_DIR=!CAND_%%I!"
        if "!GAME_DIR!"=="" set "GAME_DIR=!USER_CHOICE!"
    )
) else (
    set /p "GAME_DIR=Enter path to your Sudden Strike Resource War folder: "
)
set "GAME_DIR=!GAME_DIR:"=!"

:validate_uninstall
if not exist "%GAME_DIR%\sudtest.ini" (
    echo ERROR: sudtest.ini not found in "%GAME_DIR%".
    if "%NON_INTERACTIVE%"=="0" pause
    exit /b 1
)

if exist "%GAME_DIR%\sudtest.ini.bak" (
    copy /y "%GAME_DIR%\sudtest.ini.bak" "%GAME_DIR%\sudtest.ini" >nul
    echo Restored sudtest.ini from sudtest.ini.bak
)

if exist "%GAME_DIR%\mod_desc.sue" del /q "%GAME_DIR%\mod_desc.sue"
if exist "%GAME_DIR%\mod_lng.sue" del /q "%GAME_DIR%\mod_lng.sue"

for %%F in ("%PACK_DIR%missions\dist\*.ssm") do (
    if exist "%GAME_DIR%\maps\single\%%~nxF" del /q "%GAME_DIR%\maps\single\%%~nxF"
)

echo Uninstalled Forgotten Fronts cleanly from "%GAME_DIR%".
if "%NON_INTERACTIVE%"=="0" pause
