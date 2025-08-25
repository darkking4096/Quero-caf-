"""
🔧 VERIFICAR E CORRIGIR EVOLUTION
Script para diagnosticar e resolver problemas
"""

import httpx
import json
import time

# Configurações
EVOLUTION_URL = "http://localhost:8080"
EVOLUTION_API_KEY = "1E2C041A9902-462F-97CC-B7CD6AD394AE"

print("=" * 60)
print("🔧 DIAGNÓSTICO COMPLETO DO SISTEMA")
print("=" * 60)

def verificar_evolution():
    """Verifica se Evolution está online"""
    print("\n[1] Verificando Evolution API...")
    
    try:
        response = httpx.get(f"{EVOLUTION_URL}/", timeout=5)
        if response.status_code == 200:
            print("    ✅ Evolution API está ONLINE")
            return True
        else:
            print(f"    ❌ Evolution retornou status: {response.status_code}")
            return False
    except Exception as e:
        print(f"    ❌ Evolution OFFLINE: {e}")
        return False

def listar_instancias():
    """Lista todas as instâncias"""
    print("\n[2] Listando instâncias...")
    
    try:
        response = httpx.get(
            f"{EVOLUTION_URL}/instance/fetchInstances",
            headers={"apikey": EVOLUTION_API_KEY},
            timeout=10
        )
        
        if response.status_code == 200:
            instances = response.json()
            
            if not instances:
                print("    ❌ NENHUMA instância encontrada!")
                return None
            
            print(f"    ✅ Encontradas {len(instances)} instância(s):")
            
            instancias_encontradas = []
            for inst in instances:
                # Tentar diferentes estruturas de resposta
                if isinstance(inst, dict):
                    # Estrutura 1: instance.instanceName
                    if 'instance' in inst and isinstance(inst['instance'], dict):
                        nome = inst['instance'].get('instanceName', '')
                        status = inst['instance'].get('status', 'desconhecido')
                    # Estrutura 2: direto no objeto
                    else:
                        nome = inst.get('instanceName', inst.get('name', ''))
                        status = inst.get('status', 'desconhecido')
                else:
                    continue
                
                if nome:
                    print(f"      - Nome: {nome}")
                    print(f"        Status: {status}")
                    instancias_encontradas.append(nome)
            
            return instancias_encontradas
        else:
            print(f"    ❌ Erro ao listar: Status {response.status_code}")
            print(f"       Resposta: {response.text[:200]}")
            return None
            
    except Exception as e:
        print(f"    ❌ Erro: {e}")
        return None

def verificar_conexao(nome_instancia):
    """Verifica o estado de conexão de uma instância"""
    print(f"\n[3] Verificando conexão da instância '{nome_instancia}'...")
    
    try:
        response = httpx.get(
            f"{EVOLUTION_URL}/instance/connectionState/{nome_instancia}",
            headers={"apikey": EVOLUTION_API_KEY},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            state = data.get('state', 'desconhecido')
            
            if state == 'open':
                print(f"    ✅ WhatsApp CONECTADO!")
            else:
                print(f"    ⚠️ WhatsApp status: {state}")
            
            return state
        else:
            print(f"    ❌ Erro ao verificar: {response.status_code}")
            return None
            
    except Exception as e:
        print(f"    ❌ Erro: {e}")
        return None

def verificar_webhook(nome_instancia):
    """Verifica configuração do webhook"""
    print(f"\n[4] Verificando webhook da instância '{nome_instancia}'...")
    
    try:
        response = httpx.get(
            f"{EVOLUTION_URL}/webhook/find/{nome_instancia}",
            headers={"apikey": EVOLUTION_API_KEY},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            
            if data:
                enabled = data.get('enabled', False)
                url = data.get('url', '')
                events = data.get('events', [])
                
                print(f"    Habilitado: {'✅ SIM' if enabled else '❌ NÃO'}")
                print(f"    URL: {url}")
                print(f"    Eventos: {', '.join(events[:3])}...")
                
                # Verificar se está correto
                if enabled and 'host.docker.internal:8000' in url:
                    print("    ✅ Webhook configurado CORRETAMENTE!")
                    return True
                else:
                    print("    ⚠️ Webhook precisa ser configurado")
                    return False
            else:
                print("    ❌ Webhook NÃO configurado")
                return False
        else:
            print(f"    ❌ Erro: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"    ❌ Erro: {e}")
        return False

def configurar_webhook(nome_instancia):
    """Configura o webhook corretamente"""
    print(f"\n[5] Configurando webhook para '{nome_instancia}'...")
    
    webhook_url = "http://host.docker.internal:8000/webhook"
    
    try:
        response = httpx.put(
            f"{EVOLUTION_URL}/webhook/set/{nome_instancia}",
            headers={
                "apikey": EVOLUTION_API_KEY,
                "Content-Type": "application/json"
            },
            json={
                "enabled": True,
                "url": webhook_url,
                "webhookByEvents": False,
                "webhookBase64": False,
                "events": [
                    "messages.upsert",
                    "messages.update", 
                    "connection.update"
                ]
            },
            timeout=30
        )
        
        if response.status_code in [200, 201]:
            print(f"    ✅ Webhook configurado com SUCESSO!")
            print(f"    URL: {webhook_url}")
            return True
        else:
            print(f"    ❌ Erro ao configurar: {response.status_code}")
            print(f"    Resposta: {response.text[:200]}")
            return False
            
    except Exception as e:
        print(f"    ❌ Erro: {e}")
        return False

def testar_envio(nome_instancia):
    """Testa envio de mensagem"""
    print(f"\n[6] Testando envio de mensagem...")
    
    try:
        response = httpx.post(
            f"{EVOLUTION_URL}/message/sendText/{nome_instancia}",
            headers={
                "apikey": EVOLUTION_API_KEY,
                "Content-Type": "application/json"
            },
            json={
                "number": "556294129470",  # Seu número
                "text": "🔧 TESTE DE DIAGNÓSTICO\n\nSe você recebeu esta mensagem, o sistema está funcionando!",
                "delay": 1000
            },
            timeout=30
        )
        
        if response.status_code in [200, 201]:
            print("    ✅ Mensagem de teste ENVIADA!")
            return True
        else:
            print(f"    ❌ Erro ao enviar: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"    ❌ Erro: {e}")
        return False

# EXECUTAR DIAGNÓSTICO
if __name__ == "__main__":
    
    # 1. Verificar Evolution
    if not verificar_evolution():
        print("\n❌ Evolution não está rodando!")
        print("Solução: Inicie o Evolution com 'docker-compose up -d'")
        exit(1)
    
    # 2. Listar instâncias
    instancias = listar_instancias()
    
    if not instancias:
        print("\n❌ Nenhuma instância encontrada!")
        print("Solução: Crie uma instância nova")
        exit(1)
    
    # 3. Escolher instância
    if len(instancias) == 1:
        nome_escolhido = instancias[0]
        print(f"\n✅ Usando instância: {nome_escolhido}")
    else:
        print("\n📋 Múltiplas instâncias encontradas:")
        for i, nome in enumerate(instancias, 1):
            print(f"  [{i}] {nome}")
        
        escolha = input("\nEscolha o número da instância (ou Enter para primeira): ").strip()
        
        if escolha and escolha.isdigit():
            idx = int(escolha) - 1
            if 0 <= idx < len(instancias):
                nome_escolhido = instancias[idx]
            else:
                nome_escolhido = instancias[0]
        else:
            nome_escolhido = instancias[0]
        
        print(f"\n✅ Instância escolhida: {nome_escolhido}")
    
    # 4. Verificar conexão
    estado = verificar_conexao(nome_escolhido)
    
    if estado != 'open':
        print("\n⚠️ WhatsApp não está conectado!")
        print("Solução: Reconecte no Evolution Manager")
    
    # 5. Verificar webhook
    webhook_ok = verificar_webhook(nome_escolhido)
    
    if not webhook_ok:
        resposta = input("\n🔧 Deseja configurar o webhook agora? (s/n): ").strip().lower()
        if resposta == 's':
            configurar_webhook(nome_escolhido)
    
    # 6. Teste de envio
    resposta = input("\n📤 Deseja enviar mensagem de teste? (s/n): ").strip().lower()
    if resposta == 's':
        testar_envio(nome_escolhido)
    
    # RESUMO FINAL
    print("\n" + "=" * 60)
    print("📊 RESUMO DO DIAGNÓSTICO")
    print("=" * 60)
    print(f"✅ Evolution API: ONLINE")
    print(f"✅ Instância: {nome_escolhido}")
    print(f"✅ WhatsApp: {'CONECTADO' if estado == 'open' else 'DESCONECTADO'}")
    print(f"✅ Webhook: {'CONFIGURADO' if webhook_ok else 'PRECISA CONFIGURAR'}")
    print("=" * 60)
    
    print("\n📝 IMPORTANTE:")
    print(f"1. Atualize o nome da instância no seu código:")
    print(f"   EVOLUTION_INSTANCE = '{nome_escolhido}'")
    print(f"2. Execute o Fernanda DEBUG v4 para identificar problemas")
    print(f"3. O dashboard mostrará TODOS os webhooks recebidos")
    print("=" * 60)
