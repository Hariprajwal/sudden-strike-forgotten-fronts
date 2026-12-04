@echo off
setlocal EnableDelayedExpansion
title Forgotten Fronts - Sudden Strike: Resource War Installer

set "PACK_DIR=%~dp0"
set "GAME_DIR=%~1"
set "NON_INTERACTIVE=0"
if not "%GAME_DIR%"=="" (
    set "NON_INTERACTIVE=1"
    set "GAME_DIR=!GAME_DIR:"=!"
)

if not exist "%PACK_DIR%mod_units\dist\mod_desc.sue" (
    echo ERROR: Missing "%PACK_DIR%mod_units\dist\mod_desc.sue". Extract the full ZIP before running.
    if "%NON_INTERACTIVE%"=="0" pause
    exit /b 1
)

if "%NON_INTERACTIVE%"=="1" goto :validate_game_dir

echo ===========================================================================
echo  Sudden Strike: Resource War - Forgotten Fronts Installer
echo ===========================================================================
echo.
echo Scanning drives C through Z for Sudden Strike: Resource War...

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

echo.
if !FOUND_COUNT! GTR 0 (
    echo Detected game installations:
    for /L %%I in (1,1,!FOUND_COUNT!) do (
        echo   [%%I] !CAND_%%I!
    )
) else (
    echo No installation auto-detected in standard folders.
)
echo   [B] Browse for folder ^(C:, D:, or any drive^)
echo   [P] Type or paste a custom folder path
echo.

:choose_target
if !FOUND_COUNT! GTR 0 (
    set "USER_CHOICE="
    set /p "USER_CHOICE=Select [1-!FOUND_COUNT!], [B]rowse, or [P]ath ^(Press Enter for [1]^): "
    if "!USER_CHOICE!"=="" set "USER_CHOICE=1"
) else (
    set "USER_CHOICE="
    set /p "USER_CHOICE=Select [B]rowse or [P]ath: "
)

if /I "!USER_CHOICE!"=="B" goto :browse_folder
if /I "!USER_CHOICE!"=="P" goto :manual_path

for /L %%I in (1,1,!FOUND_COUNT!) do (
    if "!USER_CHOICE!"=="%%I" (
        set "GAME_DIR=!CAND_%%I!"
        goto :validate_game_dir
    )
)

rem Also allow pasting a path directly at the first prompt
set "MAYBE_PATH=!USER_CHOICE:"=!"
if exist "!MAYBE_PATH!\sudtest.ini" (
    set "GAME_DIR=!MAYBE_PATH!"
    goto :validate_game_dir
)

echo Invalid selection "!USER_CHOICE!". Try again.
goto :choose_target

:browse_folder
set "GAME_DIR="
echo Opening Windows folder picker...
for /f "usebackq delims=" %%F in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "$sh = New-Object -ComObject Shell.Application; $f = $sh.BrowseForFolder(0, 'Select your Sudden Strike: Resource War folder (where sudtest.ini is)', 0, 0); if ($f) { $f.Self.Path }"`) do set "GAME_DIR=%%F"
if "%GAME_DIR%"=="" (
    echo Cancelled folder selection.
    goto :choose_target
)
goto :validate_game_dir

:manual_path
set "GAME_DIR="
set /p "GAME_DIR=Enter full path to your Sudden Strike Resource War folder ^(e.g. D:\Games\Sudden Strike Resource War^): "
set "GAME_DIR=!GAME_DIR:"=!"

:validate_game_dir
if "%GAME_DIR%"=="" (
    echo ERROR: No game folder provided.
    if "%NON_INTERACTIVE%"=="0" pause
    exit /b 1
)
if "%GAME_DIR:~-1%"=="\" set "GAME_DIR=%GAME_DIR:~0,-1%"

if not exist "%GAME_DIR%\sudtest.ini" (
    echo.
    echo ERROR: sudtest.ini not found in "%GAME_DIR%".
    if "%NON_INTERACTIVE%"=="0" (
        echo Please pick a valid game folder or copy files manually per README.md.
        goto :choose_target
    )
    exit /b 1
)

echo.
echo Target Game Folder : %GAME_DIR%
echo Pack Folder        : %PACK_DIR%
echo.

if not exist "%GAME_DIR%\sudtest.ini.bak" (
    copy /y "%GAME_DIR%\sudtest.ini" "%GAME_DIR%\sudtest.ini.bak" >nul
    echo [1/4] Backed up sudtest.ini to sudtest.ini.bak
) else (
    echo [1/4] Preserving existing sudtest.ini.bak
)

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$iniPath = Join-Path $env:GAME_DIR 'sudtest.ini';" ^
  "$enc = [System.Text.Encoding]::GetEncoding(1252);" ^
  "$raw = [System.IO.File]::ReadAllText($iniPath, $enc);" ^
  "$inData = $false;" ^
  "$lines = [System.Text.RegularExpressions.Regex]::Split($raw, '(?<=\r?\n)');" ^
  "$out = New-Object System.Text.StringBuilder;" ^
  "foreach ($line in $lines) {" ^
  "  if ($line -eq '') { continue }" ^
  "  $s = $line.Trim();" ^
  "  if ($s -match '^\[.*\]$') { $inData = ($s.ToLower() -eq '[data]'); [void]$out.Append($line); continue }" ^
  "  if ($inData -and -not $s.StartsWith(';')) {" ^
  "    $eol = ''; if ($line -match '(\r?\n)$') { $eol = $Matches[1] };" ^
  "    $body = $line.Substring(0, $line.Length - $eol.Length);" ^
  "    foreach ($kv in @(@('Common','mod_lng.sue'), @('Menu','mod_lng.sue'), @('Game','mod_desc.sue'))) {" ^
  "      $k = $kv[0]; $tok = $kv[1];" ^
  "      if ($body.StartsWith($k + '=')) {" ^
  "        $rhs = $body.Substring($k.Length + 1);" ^
  "        $parts = @($rhs.Split(';') | Where-Object { $_ -ne '' });" ^
  "        $has = ($parts | ForEach-Object { $_.ToLower() }) -contains $tok.ToLower();" ^
  "        if (-not $has) { if ($rhs) { $rhs = $tok + ';' + $rhs } else { $rhs = $tok }; $body = $k + '=' + $rhs }" ^
  "      }" ^
  "    }" ^
  "    $line = $body + $eol;" ^
  "  }" ^
  "  [void]$out.Append($line);" ^
  "}" ^
  "[System.IO.File]::WriteAllText($iniPath, $out.ToString(), $enc);"

if errorlevel 1 (
    echo ERROR: Failed updating sudtest.ini. Restoring backup if needed.
    if "%NON_INTERACTIVE%"=="0" pause
    exit /b 1
)
echo [2/4] Configured sudtest.ini with mod_lng.sue and mod_desc.sue

copy /y "%PACK_DIR%mod_units\dist\mod_desc.sue" "%GAME_DIR%\mod_desc.sue" >nul
copy /y "%PACK_DIR%mod_units\dist\mod_lng.sue" "%GAME_DIR%\mod_lng.sue" >nul
echo [3/4] Copied mod_desc.sue and mod_lng.sue

if not exist "%GAME_DIR%\maps\single" mkdir "%GAME_DIR%\maps\single"
copy /y "%PACK_DIR%missions\dist\*.ssm" "%GAME_DIR%\maps\single\" >nul
echo [4/4] Copied all 10 single-player missions into maps\single\

echo.
echo ===========================================================================
echo  Forgotten Fronts installed successfully!
echo  Launch Sudden Strike: Resource War and open Single Player / Single Missions.
echo ===========================================================================
echo.
if "%NON_INTERACTIVE%"=="0" pause
