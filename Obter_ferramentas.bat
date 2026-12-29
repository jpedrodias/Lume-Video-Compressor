@echo off
setlocal EnableExtensions DisableDelayedExpansion
title Lume - Preparar o codigo-fonte
pushd "%~dp0" || exit /b 1
echo Preparacao do repositorio. Requer Internet uma vez.
echo A obter o Python do projeto e a verificar o SHA-256...
set "LUME_TMP=%TEMP%\lume-%RANDOM%-%RANDOM%-%RANDOM%"
mkdir "%LUME_TMP%" || goto erro
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -NonInteractive -Command ^
  "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue';" ^
  "$p=(Get-Content -LiteralPath 'scripts\dependencias.json' -Raw | ConvertFrom-Json).python;" ^
  "$zip=Join-Path $env:LUME_TMP 'python.zip';" ^
  "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12;" ^
  "Invoke-WebRequest -UseBasicParsing -Uri $p.url -OutFile $zip;" ^
  "if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $p.sha256) {throw 'SHA-256 do Python incorreto'};" ^
  "Add-Type -AssemblyName System.IO.Compression.FileSystem;" ^
  "[IO.Compression.ZipFile]::ExtractToDirectory($zip,(Join-Path $env:LUME_TMP 'runtime'))"
if errorlevel 1 goto falhou
"%LUME_TMP%\runtime\tools\python.exe" -I -B -u ".\scripts\dependencias.py" --cache "%LUME_TMP%"
if errorlevel 1 goto falhou
rmdir /s /q "%LUME_TMP%"
popd
echo Pode agora usar Iniciar.bat, Testar.bat ou Construir_EXE.bat sem Internet.
if /i not "%~1"=="--sem-pausa" pause
exit /b 0

:falhou
rmdir /s /q "%LUME_TMP%"
:erro
echo Falha na preparacao. Confirme a ligacao, o espaco livre e as mensagens acima.
popd
if /i not "%~1"=="--sem-pausa" pause
exit /b 1
