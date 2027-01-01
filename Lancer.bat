@echo off
rem Installe ce qui manque, puis ouvre l application du Projet 6.
setlocal
cd /d "%~dp0"
where python >nul 2>nul || (echo Python est absent : l installer depuis https://www.python.org puis relancer. & pause & exit /b 1)
if not exist ".venv\Scripts\python.exe" (
  echo Preparation de Python, une seule fois...
  python -m venv .venv || (pause & exit /b 1)
)
".venv\Scripts\python.exe" -c "import numpy, torch, PIL, pycolmap, imageio_ffmpeg, matplotlib" 2>nul || (
  echo Installation des modules Python, une seule fois. Cela peut prendre plusieurs minutes...
  ".venv\Scripts\python.exe" -m pip install numpy torch pillow matplotlib "pycolmap>=4.0" imageio-ffmpeg || (pause & exit /b 1)
)
if not exist "outils" mkdir outils
if not exist "outils\brush\brush_app.exe" (
  echo Telechargement de Brush 0.3.0 depuis GitHub, environ 150 Mo...
  curl -L -o outils\brush.zip https://github.com/ArthurBrussee/brush/releases/download/v0.3.0/brush-app-x86_64-pc-windows-msvc.zip || (pause & exit /b 1)
  powershell -NoProfile -Command "if ((Get-FileHash outils\brush.zip).Hash -ne 'B68E3E9CF052D51BF3EE30776FA5A364DE7F2BA13B58443128FF797BB7BCFCD6') { Write-Host 'Fichier Brush incorrect'; exit 1 }; Expand-Archive outils\brush.zip outils\brush -Force" || (pause & exit /b 1)
)
where node >nul 2>nul || (echo Node.js est absent : l installer depuis https://nodejs.org pour pouvoir creer des objets.)
if not exist "outils\node_modules\@playcanvas\splat-transform" (
  where node >nul 2>nul && call npm install --prefix outils @playcanvas/splat-transform
)
".venv\Scripts\python.exe" app.py
pause
