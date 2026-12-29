@echo off
setlocal EnableExtensions DisableDelayedExpansion
title Lume - Compressor de video
pushd "%~dp0" || goto erro
if not exist ".\ferramentas\python\python.exe" goto erro
".\ferramentas\python\python.exe" -I -B ".\preparar.py"
if errorlevel 1 goto erro
popd
exit /b 0
:erro
echo.
echo Nao foi possivel iniciar. Extraia todo o ZIP para uma pasta local com permissao de escrita.
echo Se recebeu o codigo-fonte, execute primeiro Obter_ferramentas.bat.
echo Consulte o LEIA-ME.txt e a mensagem acima.
pause
exit /b 1
