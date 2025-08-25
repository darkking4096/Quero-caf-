@echo off
cls
color 0A
title Fernanda v6 - Sistema Corrigido

echo ============================================================
echo     FERNANDA v6 - SISTEMA CORRIGIDO
echo ============================================================
echo.
echo CORRECOES IMPLEMENTADAS:
echo - Anti-duplicacao de mensagens
echo - Respostas naturais e variadas
echo - Controle de processamento
echo - Cache inteligente
echo.
pause

:menu
cls
echo ============================================================
echo     ESCOLHA UMA OPCAO
echo ============================================================
echo.
echo [1] Verificar Evolution API
echo [2] Configurar Webhook
echo [3] Iniciar Fernanda v6
echo [4] Ver Dashboard no navegador
echo [5] Limpar cache/banco de dados
echo [6] Teste completo do sistema
echo [7] Sair
echo.

set /p opcao="Digite o numero: "

if "%opcao%"=="1" goto verificar
if "%opcao%"=="2" goto webhook
if "%opcao%"=="3" goto iniciar
if "%opcao%"=="4" goto dashboard
if "%opcao%"=="5" goto limpar
if "%opcao%"=="6" goto teste
if "%opcao%"=="7" exit

goto menu

:verificar
cls
echo ============================================================
echo     VERIFICANDO EVOLUTION API
echo ============================================================
echo.

python -c "import httpx; r=httpx.get('http://localhost:8080'); print('OK - Evolution online!' if r.status_code==200 else 'ERRO - Evolution offline')"
echo.
python -c "import httpx; r=httpx.get('http://localhost:8080/instance/fetchInstances',headers={'apikey':'1E2C041A9902-462F-97CC-B7CD6AD394AE'}); print(f'Instancias: {len(r.json())}' if r.status_code==200 else 'Erro ao verificar')"

echo.
pause
goto menu

:webhook
cls
echo ============================================================
echo     CONFIGURANDO WEBHOOK
echo ============================================================
echo.

if not exist corrigir_webhook.py (
    echo ERRO: Arquivo corrigir_webhook.py nao encontrado!
    echo Copie o codigo do script de configuracao
    pause
    goto menu
)

python corrigir_webhook.py

echo.
pause
goto menu

:iniciar
cls
echo ============================================================
echo     INICIANDO FERNANDA v6
echo ============================================================
echo.
echo RECURSOS ATIVOS:
echo ----------------
echo [OK] Anti-duplicacao por hash
echo [OK] Cache com limpeza automatica
echo [OK] Respostas naturais e variadas
echo [OK] Controle de processos simultaneos
echo.
echo ACESSOS:
echo --------
echo Dashboard: http://localhost:8000
echo Status: http://localhost:8000/status
echo.
echo Para PARAR: Pressione CTRL+C
echo ============================================================
echo.

if not exist fernanda_v6.py (
    echo ERRO: Arquivo fernanda_v6.py nao encontrado!
    echo Copie o codigo da Fernanda v6
    pause
    goto menu
)

python fernanda_v6.py

pause
goto menu

:dashboard
cls
echo ============================================================
echo     ABRINDO DASHBOARD
echo ============================================================
echo.

start http://localhost:8000

echo Dashboard aberto no navegador!
echo.
pause
goto menu

:limpar
cls
echo ============================================================
echo     LIMPANDO CACHE E BANCO DE DADOS
echo ============================================================
echo.
echo ATENCAO: Isso vai apagar todas as conversas!
echo.

set /p confirma="Tem certeza? (s/n): "
if /i not "%confirma%"=="s" goto menu

echo.
echo Limpando arquivos...

if exist data\fernanda_v6.db del data\fernanda_v6.db
if exist data\debug.db del data\debug.db
if exist data\fernanda.db del data\fernanda.db

echo.
echo Limpando cache via API...
curl -X POST http://localhost:8000/limpar-cache 2>nul

echo.
echo Cache e banco limpos!
echo.
pause
goto menu

:teste
cls
echo ============================================================
echo     TESTE COMPLETO DO SISTEMA
echo ============================================================
echo.

echo [1] Verificando Evolution...
python -c "import httpx; print('OK' if httpx.get('http://localhost:8080').status_code==200 else 'ERRO')"

echo.
echo [2] Verificando instancia...
python -c "import httpx; r=httpx.get('http://localhost:8080/instance/connectionState/clinica',headers={'apikey':'1E2C041A9902-462F-97CC-B7CD6AD394AE'}); print(f'Status: {r.json().get(\"state\")}' if r.status_code==200 else 'Erro')"

echo.
echo [3] Verificando webhook...
python -c "import httpx; r=httpx.get('http://localhost:8080/webhook/find/clinica',headers={'apikey':'1E2C041A9902-462F-97CC-B7CD6AD394AE'}); d=r.json() if r.status_code==200 else {}; print('Webhook:', 'Configurado' if d.get('enabled') else 'Nao configurado')"

echo.
echo [4] Verificando Fernanda v6...
curl -s http://localhost:8000/status 2>nul
if %errorlevel%==0 (
    echo Fernanda v6: ONLINE
) else (
    echo Fernanda v6: OFFLINE
)

echo.
echo ============================================================
echo RESUMO DO TESTE
echo ============================================================
echo.
echo Se tudo estiver OK, o sistema esta pronto!
echo Caso contrario:
echo - Execute opcao 2 para configurar webhook
echo - Execute opcao 3 para iniciar Fernanda
echo.
pause
goto menu