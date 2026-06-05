@echo off
chcp 65001 >nul
echo ============================================
echo   Packaging XianFan Video Toolbox Pro
echo ============================================
cd /d "%~dp0"

REM Clean old build
if exist dist\Ï¡·¹ÊÓÆµ¹¤¾ßÏäPro rmdir /s /q dist\Ï¡·¹ÊÓÆµ¹¤¾ßÏäPro
if exist build\Ï¡·¹ÊÓÆµ¹¤¾ßÏäPro rmdir /s /q build\Ï¡·¹ÊÓÆµ¹¤¾ßÏäPro

pyinstaller --noconfirm --onedir --windowed ^
    --name "Ï¡·¹ÊÓÆµ¹¤¾ßÏäPro" ^
    --add-data "pages;pages" ^
    --hidden-import faster_whisper ^
    --hidden-import translators ^
    --hidden-import ctranslate2 ^
    --hidden-import huggingface_hub ^
    --hidden-import tokenizers ^
    --hidden-import torch ^
    --hidden-import torchaudio ^
    main.py

if errorlevel 1 (
    echo.
    echo ============================================
    echo   BUILD FAILED!
    echo ============================================
    pause
    exit /b 1
)

REM Create start.bat in dist folder
echo @echo off > "dist\Ï¡·¹ÊÓÆµ¹¤¾ßÏäPro\start.bat"
echo chcp 65001 ^>nul >> "dist\Ï¡·¹ÊÓÆµ¹¤¾ßÏäPro\start.bat"
echo cd /d "%%~dp0" >> "dist\Ï¡·¹ÊÓÆµ¹¤¾ßÏäPro\start.bat"
echo start "" "Ï¡·¹ÊÓÆµ¹¤¾ßÏäPro.exe" >> "dist\Ï¡·¹ÊÓÆµ¹¤¾ßÏäPro\start.bat"

echo.
echo ============================================
echo   Done! Output: dist\Ï¡·¹ÊÓÆµ¹¤¾ßÏäPro\
echo   Run: dist\Ï¡·¹ÊÓÆµ¹¤¾ßÏäPro\Ï¡·¹ÊÓÆµ¹¤¾ßÏäPro.exe
echo ============================================
pause
