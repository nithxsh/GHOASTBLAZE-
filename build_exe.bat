@echo off
:: ============================================================
:: GhostBlaze - Build EXE Script
:: Run this AFTER all models are downloaded.
:: ============================================================
setlocal enabledelayedexpansion

title GhostBlaze - Building EXE

echo.
echo =====================================================
echo   GhostBlaze EXE Builder
echo =====================================================
echo.

:: Change to the chat_app directory (where main.py is)
cd /d "%~dp0"

:: Check models exist
set MODELS_DIR=llm\models
set MISSING=0

echo [1/4] Checking model files...

if not exist "%MODELS_DIR%\qwen1_5-0_5b-chat-q8_0.gguf" (
    echo   [MISSING] Qwen 0.5B  - Run: python download_gemma.py
    set MISSING=1
) else (
    echo   [OK]      Qwen 0.5B
)

if not exist "%MODELS_DIR%\gemma-2-2b-it-Q4_K_M.gguf" (
    echo   [MISSING] Gemma 2B   - Run: python download_gemma.py
    set MISSING=1
) else (
    echo   [OK]      Gemma 2B
)

if not exist "%MODELS_DIR%\moondream2-text-model-f16.gguf" (
    echo   [MISSING] Moondream2 Text - Download from Settings
    set MISSING=1
) else (
    echo   [OK]      Moondream2 Text
)

if not exist "%MODELS_DIR%\moondream2-mmproj-f16.gguf" (
    echo   [MISSING] Moondream2 Proj - Download from Settings
    set MISSING=1
) else (
    echo   [OK]      Moondream2 Projector
)

if %MISSING%==1 (
    echo.
    echo [WARNING] Some models are missing!
    echo          The EXE will be built WITHOUT the missing models.
    echo          Users will need to download them from Settings inside the app.
    echo.
    pause
)

echo.
echo [2/4] Cleaning old build artifacts...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"
echo       Done.

echo.
echo [3/4] Building EXE with PyInstaller...
echo       This may take 5-15 minutes...
echo.

pyinstaller GhostBlaze.spec --noconfirm --clean

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Build FAILED. Check the output above for errors.
    pause
    exit /b 1
)

echo.
echo [4/4] Build complete!
echo.
echo =====================================================
echo   Output: dist\GhostBlaze\GhostBlaze.exe
echo =====================================================
echo.
echo   To distribute GhostBlaze, share the ENTIRE folder:
echo     dist\GhostBlaze\
echo.
echo   (Do NOT share only the .exe - it needs the folder)
echo.

:: Open the output folder
explorer "dist\GhostBlaze"

pause
