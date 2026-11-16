@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
title ReviveByDeath - Release ^& Upload Tool

:menu
cls
echo ====================================================================
echo               ReviveByDeath - Auto Build ^& Release Tool
echo ====================================================================
echo  [1] Gom tat ca 6 file jar vao ./dist (Collect Jars)
echo  [2] Build lai 1 loader cu the (NeoForge 1.21.1 / Fabric / etc.)
echo  [3] Build lai tat ca 6 phien ban ^& gom vao ./dist
echo  [4] Mo thu muc ./dist trong Windows Explorer (Xem 6 file jar)
echo --------------------------------------------------------------------
echo  [5] Kiem tra Token Modrinth ^& CurseForge (Test API Connection)
echo  [6] Chay thu nghiem upload (Dry Run - Kiem tra metadata)
echo  [7] Tu dong upload len Modrinth (Can MODRINTH_TOKEN)
echo  [8] Tu dong upload len CurseForge (Can CURSEFORGE_TOKEN)
echo  [9] Tu dong upload ca Modrinth ^& CurseForge
echo --------------------------------------------------------------------
echo  [0] Thoat
echo ====================================================================
set "choice="
set /p choice="Chon thao tac (0-9): "

if "%choice%"=="1" goto collect
if "%choice%"=="2" goto build_one
if "%choice%"=="3" goto build_all
if "%choice%"=="4" goto open_dist
if "%choice%"=="5" goto check_tokens
if "%choice%"=="6" goto dry_run
if "%choice%"=="7" goto modrinth
if "%choice%"=="8" goto curseforge
if "%choice%"=="9" goto upload_all
if "%choice%"=="0" exit /b
goto menu

:collect
python scripts\release.py --collect
pause
goto menu

:build_one
cls
echo ====================================================================
echo  Chon module can build:
echo ====================================================================
echo  [1] neoforge       (NeoForge 1.21.1 - Uu tien nhat)
echo  [2] fabric         (Fabric 1.21.1)
echo  [3] forge          (Forge 1.21.1)
echo  [4] neoforge-1.20.1 (NeoForge 1.20.1)
echo  [5] fabric-1.20.1   (Fabric 1.20.1)
echo  [6] forge-1.20.1    (Forge 1.20.1)
echo  [0] Quay lai
echo ====================================================================
set "mod_choice="
set /p mod_choice="Chon module: "
if "%mod_choice%"=="0" goto menu
if "%mod_choice%"=="1" python scripts\release.py --build neoforge
if "%mod_choice%"=="2" python scripts\release.py --build fabric
if "%mod_choice%"=="3" python scripts\release.py --build forge
if "%mod_choice%"=="4" python scripts\release.py --build neoforge-1.20.1
if "%mod_choice%"=="5" python scripts\release.py --build fabric-1.20.1
if "%mod_choice%"=="6" python scripts\release.py --build forge-1.20.1
pause
goto menu

:build_all
python scripts\release.py --build all
pause
goto menu

:open_dist
python scripts\release.py --open
goto menu

:check_tokens
python scripts\release.py --check-token
pause
goto menu

:dry_run
python scripts\release.py --upload-all --dry-run
pause
goto menu

:modrinth
python scripts\release.py --upload-modrinth
pause
goto menu

:curseforge
python scripts\release.py --upload-curseforge
pause
goto menu

:upload_all
python scripts\release.py --upload-all
pause
goto menu
