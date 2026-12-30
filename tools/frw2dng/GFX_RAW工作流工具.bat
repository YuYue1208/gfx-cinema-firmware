@echo off
chcp 65001 <nul >nul
setlocal enabledelayedexpansion
title GFX100 / GFX100S 硬件 RAW (FRW → CinemaDNG) 中文一键工作流工具 v15.0.0

set "EXE=%~dp0frw2dng.exe"
if not exist "!EXE!" (
    echo [错误] 未在当前目录找到 frw2dng.exe！请确保本脚本与 frw2dng.exe 在同一目录。
    pause
    exit /b 1
)

echo ============================================================================
echo   FUJIFILM GFX100 / GFX100S 硬件 LSRAW → CinemaDNG 1.4+ 中文工作流 v15.0.0
echo   一代机真实 LibRaw D65 色彩矩阵 ^| 多线程并行解码 ^| 自动兼容 GXxxxx 与 G5xxxx
echo   致谢上游先驱项目: open-gfx100ii / fraw-tool (Riho-He) ^& LibRaw
echo ============================================================================
echo.

rem 拖拽文件或 SD 卡文件夹直接启动
if not "%~1"=="" (
    set "SRC=%~1"
    call :norm_path SRC
    if exist "!SRC!\*" (
        set "DST=%~dp0CinemaDNG_输出"
        echo [拖拽目录模式] 正在批量扫描目录: "!SRC!"
        echo [输出根目录]   "!DST!"
        echo.
        "!EXE!" --batch "!SRC!" "!DST!" --lang zh
        set "RC=!errorlevel!"
        echo.
        pause
        exit /b !RC!
    ) else (
        set "DST=%~dpn1_CinemaDNG"
        echo [拖拽单文件模式] 输入: "!SRC!"
        echo [输出目录]       "!DST!"
        echo.
        "!EXE!" "!SRC!" "!DST!" --lang zh
        set "RC=!errorlevel!"
        echo.
        pause
        exit /b !RC!
    )
)

echo 请选择工作模式：
echo   [1] 批量扫描整张 SD 卡目录（自动识别单卡 GXxxxx/G5xxxx 及同目录双卡 RAID-0）
echo   [2] 双卡槽分离 RAID-0 批量转码（分别指定卡槽 A 与卡槽 B 的盘符）
echo   [3] 批量扫描并生成 12-bit 紧凑打包 CinemaDNG（节省 25%% 硬盘空间）
echo   [4] 视频双增益 DOL-HDR 融合转码（生成 16-bit 线性 HDR CinemaDNG）
echo   [5] 运行内置 LibRaw-exact 有损/无损往返自检
echo.
set "CHOICE="
set /p "CHOICE=请输入数字 (1-5，默认 1): "
call :norm_path CHOICE
if not defined CHOICE set "CHOICE=1"

if "!CHOICE!"=="5" (
    "!EXE!" --self-test-lossy --lang zh
    set "RC=!errorlevel!"
    pause
    exit /b !RC!
)

set "SRC_A="
set /p "SRC_A=请输入 SD 卡槽 A 路径（如 D:\ 或拖入文件夹后回车）: "
call :norm_path SRC_A
if not defined SRC_A (
    echo [取消] 未输入路径。
    pause
    exit /b 1
)

set "SRC_B="
if "!CHOICE!"=="2" (
    set /p "SRC_B=请输入 SD 卡槽 B 路径（如 E:\ 或拖入文件夹后回车）: "
    call :norm_path SRC_B
)

set "OUT_DIR="
set /p "OUT_DIR=请输入 CinemaDNG 输出目录（直接回车默认输出到 %~dp0CinemaDNG_输出）: "
call :norm_path OUT_DIR
if not defined OUT_DIR set "OUT_DIR=%~dp0CinemaDNG_输出"

set "EXTRA_ARGS=--lang zh"
if "!CHOICE!"=="3" set "EXTRA_ARGS=--pack12 --lang zh"
if "!CHOICE!"=="4" set "EXTRA_ARGS=--dol-hdr --lang zh"

echo.
echo [开始转码] 多线程并行解码中...
if defined SRC_B (
    "!EXE!" --batch "!SRC_A!" "!OUT_DIR!" --sd-b "!SRC_B!" !EXTRA_ARGS!
) else (
    "!EXE!" --batch "!SRC_A!" "!OUT_DIR!" !EXTRA_ARGS!
)
set "RC=!errorlevel!"

echo.
echo ============================================================================
echo   提示：直接将输出目录下的各素材子文件夹拖入 DaVinci Resolve 媒体池，
echo   即可自动识别为一代机 GFX100/100S 真实 D65 色彩 CinemaDNG；
echo   伴随音频位于 SD 卡 DCIM 文件夹中的对应 .MOV 代理文件内。
echo ============================================================================
pause
exit /b !RC!

rem ---- 安全路径规范化：去除引号并防尾部反斜杠转义 CRT 引号（D:\ -> D:\.）----
:norm_path
set "_NP=!%~1!"
if not defined _NP exit /b 0
set "_NP=%_NP:"=%"
if not defined _NP (
    set "%~1="
    exit /b 0
)
:norm_path_loop
if "!_NP:~-1!"=="\" (
    if "!_NP:~3!"=="" if "!_NP:~1,2!"==":\" (
        set "_NP=!_NP!."
        goto :norm_path_done
    )
    set "_NP=!_NP:~0,-1!"
    if defined _NP goto :norm_path_loop
)
:norm_path_done
set "%~1=!_NP!"
set "_NP="
exit /b 0
