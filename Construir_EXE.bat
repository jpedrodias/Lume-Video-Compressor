@echo off
setlocal EnableExtensions DisableDelayedExpansion
title Lume - Criar executavel para Windows x64
pushd "%~dp0" || goto sem_pasta
if not exist ".\ferramentas\python\python.exe" goto incompleto
if not exist ".\construir.py" goto incompleto
".\ferramentas\python\python.exe" -I -B -u ".\construir.py"
if errorlevel 1 goto erro
echo.
echo Pode copiar apenas dist\Lume.exe para outro PC Windows x64.
popd
if /I not "%~1"=="--sem-pausa" pause
exit /b 0

:incompleto
echo Se recebeu o codigo-fonte, execute primeiro Obter_ferramentas.bat.
echo Mantenha todos os ficheiros juntos numa pasta local.
:erro
echo.
echo Nao foi possivel concluir a operacao. Consulte as mensagens acima.
popd
if /I not "%~1"=="--sem-pausa" pause
exit /b 1

:sem_pasta
echo Use uma pasta local com permissao de escrita.
if /I not "%~1"=="--sem-pausa" pause
exit /b 1
