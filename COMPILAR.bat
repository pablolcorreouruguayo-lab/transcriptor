@echo off
REM ============================================================
REM  COMPILAR TRANSCRIPTOR PORTABLE - SCRIPT AUTOMATICO
REM  Ejecutar este archivo en cualquier PC con internet.
REM  NO necesita permisos de administrador.
REM ============================================================

echo.
echo ============================================================
echo   TRANSCRIPTOR - Compilacion Portable Automatica
echo ============================================================
echo.

REM --- Verificar Python ---
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python no encontrado en este equipo.
    echo.
    echo Descarga Python 3.11 desde:
    echo   https://www.python.org/downloads/
    echo.
    echo Marca la opcion "Add Python to PATH" durante la instalacion.
    echo Luego vuelve a ejecutar este script.
    pause
    exit /b 1
)

echo [OK] Python encontrado:
python --version
echo.

REM --- Crear entorno virtual ---
echo [1/5] Creando entorno virtual...
if exist venv (
    echo       Entorno virtual ya existe, reutilizando...
) else (
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [ERROR] No se pudo crear el entorno virtual.
        pause
        exit /b 1
    )
)
call venv\Scripts\activate.bat
echo       [OK] Entorno virtual activado.
echo.

REM --- Instalar dependencias ---
echo [2/5] Instalando dependencias (puede tardar varios minutos)...
pip install --upgrade pip >nul 2>&1
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Fallo al instalar dependencias.
    pause
    exit /b 1
)
echo       [OK] Dependencias instaladas.
echo.

REM --- Descargar modelo Whisper ---
echo [3/5] Descargando modelo Whisper large-v3 (~3 GB, solo la primera vez)...
if exist models\large-v3 (
    echo       Modelo ya descargado, omitiendo...
) else (
    python download_model.py
    if %errorlevel% neq 0 (
        echo [ERROR] Fallo al descargar el modelo.
        pause
        exit /b 1
    )
)
echo       [OK] Modelo listo.
echo.

REM --- Descargar FFmpeg ---
echo [4/5] Verificando FFmpeg...
if exist ffmpeg\bin\ffmpeg.exe (
    echo       FFmpeg ya existe, omitiendo...
) else (
    echo       Descargando FFmpeg...
    mkdir ffmpeg\bin 2>nul
    powershell -Command "Invoke-WebRequest -Uri 'https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip' -OutFile 'ffmpeg_temp.zip'"
    if %errorlevel% neq 0 (
        echo [ERROR] No se pudo descargar FFmpeg.
        echo Descarga manualmente ffmpeg.exe y colocalo en ffmpeg\bin\ffmpeg.exe
        pause
        exit /b 1
    )
    powershell -Command "Expand-Archive 'ffmpeg_temp.zip' -DestinationPath 'ffmpeg_extract' -Force"
    for /r ffmpeg_extract %%f in (ffmpeg.exe) do (
        copy "%%f" "ffmpeg\bin\ffmpeg.exe" >nul
        goto :ffmpeg_done
    )
    :ffmpeg_done
    del ffmpeg_temp.zip 2>nul
    rmdir /s /q ffmpeg_extract 2>nul
)
echo       [OK] FFmpeg listo.
echo.

REM --- Compilar ejecutable portable ---
echo [5/5] Compilando ejecutable portable (puede tardar 5-15 minutos)...
python build_exe.py
if %errorlevel% neq 0 (
    echo [ERROR] Fallo al compilar el ejecutable.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   COMPILACION EXITOSA!
echo ============================================================
echo.
echo La carpeta portable esta en:
echo   dist\TranscriptorPortable\
echo.
echo Para usarla:
echo   1. Copia toda la carpeta "TranscriptorPortable" a un USB o al equipo destino.
echo   2. Ejecuta "TranscriptorPortable.exe" dentro de la carpeta.
echo   3. No necesitas instalar nada mas.
echo.
pause
