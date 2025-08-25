"""
🔧 CORRIGIR WEBHOOK - EVOLUTION API
Script para configurar webhook corretamente
"""

import httpx
import json
import time

# Configurações
EVOLUTION_URL = "http://localhost:8080"
EVOLUTION_API_KEY = "1E2C041A9902-462F-97CC-B7CD6AD394AE"
INSTANCE_NAME = "clinica"

print("=" * 60)
print("🔧 CONFIGURADOR DE WEBHOOK - VERSÃO CORRIGIDA")
print("=" * 60)

def verificar_instancia():
    """Verifica se a instância existe e está conectada"""
    print("\n[1] Verificando instância...")
    
    try:
        response = httpx.get(
            f"{EVOLUTION_URL}/instance/fetchInstances",
            headers={"apikey": EVOLUTION_API_KEY},
            timeout=10
        )
        
        if response.status_code == 200:
            instances = response.json()
            
            for inst in instances:
                if isinstance(inst, dict):
                    # Tentar diferentes estruturas
                    nome = None
                    status = None
                    
                    if 'instance' in inst:
                        nome = inst['instance'].get('instanceName', '')
                        status = inst['instance'].get('status', '')
                    else:
                        nome = inst.get('instanceName', '')
                        status = inst.get('status', '')
                    
                    if nome == INSTANCE_NAME:
                        print(f"✅ Instância '{INSTANCE_NAME}' encontrada!")
                        print(f"   Status: {status}")
                        return True
            
            print(f"❌ Instância '{INSTANCE_NAME}' não encontrada!")
            return False
        else:
            print(f"❌ Erro ao verificar: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False

def configurar_webhook_v2():
    """Configura webhook usando endpoint correto v2"""
    print(f"\n[2] Configurando webhook (método v2)...")
    
    webhook_url = "http://host.docker.internal:8000/webhook"
    
    # Tentar endpoint v2
    url = f"{EVOLUTION_URL}/webhook/instance/{INSTANCE_NAME}"
    
    headers = {
        "apikey": EVOLUTION_API_KEY,
        "Content-Type": "application/json"
    }
    
    payload = {
        "webhook": {
            "enabled": True,
            "url": webhook_url,
            "webhookByEvents": False,
            "webhookBase64": False,
            "events": [
                "messages.upsert",
                "messages.update",
                "connection.update"
            ]
        }
    }
    
    try:
        print(f"   Tentando endpoint: {url}")
        response = httpx.post(url, headers=headers, json=payload, timeout=30)
        
        if response.status_code in [200, 201]:
            print(f"✅ Webhook configurado com sucesso!")
            return True
        else:
            print(f"❌ Erro v2: {response.status_code}")
            print(f"   Resposta: {response.text[:200]}")
            return False
            
    except Exception as e:
        print(f"❌ Erro v2: {e}")
        return False

def configurar_webhook_v1():
    """Configura webhook usando endpoint v1 (antigo)"""
    print(f"\n[3] Tentando configuração v1 (método antigo)...")
    
    webhook_url = "http://host.docker.internal:8000/webhook"
    
    # Endpoint v1
    url = f"{EVOLUTION_URL}/webhook/set/{INSTANCE_NAME}"
    
    headers = {
        "apikey": EVOLUTION_API_KEY,
        "Content-Type": "application/json"
    }
    
    payload = {
        "enabled": True,
        "url": webhook_url,
        "webhookByEvents": False,
        "webhookBase64": False,
        "events": [
            "messages.upsert",
            "connection.update"
        ]
    }
    
    try:
        print(f"   Tentando endpoint: {url}")
        
        # Tentar com PUT
        response = httpx.put(url, headers=headers, json=payload, timeout=30)
        
        if response.status_code in [200, 201]:
            print(f"✅ Webhook configurado com sucesso (PUT)!")
            return True
        
        # Se PUT falhar, tentar POST
        response = httpx.post(url, headers=headers, json=payload, timeout=30)
        
        if response.status_code in [200, 201]:
            print(f"✅ Webhook configurado com sucesso (POST)!")
            return True
        
        print(f"❌ Erro v1: {response.status_code}")
        print(f"   Resposta: {response.text[:200]}")
        return False
        
    except Exception as e:
        print(f"❌ Erro v1: {e}")
        return False

def verificar_webhook():
    """Verifica se o webhook está configurado"""
    print(f"\n[4] Verificando configuração atual...")
    
    # Tentar diferentes endpoints
    endpoints = [
        f"{EVOLUTION_URL}/webhook/find/{INSTANCE_NAME}",
        f"{EVOLUTION_URL}/webhook/instance/{INSTANCE_NAME}",
        f"{EVOLUTION_URL}/webhook/get/{INSTANCE_NAME}"
    ]
    
    for endpoint in endpoints:
        try:
            response = httpx.get(
                endpoint,
                headers={"apikey": EVOLUTION_API_KEY},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if data:
                    print(f"✅ Webhook encontrado!")
                    
                    # Diferentes estruturas de resposta
                    webhook_data = data.get('webhook', data)
                    
                    enabled = webhook_data.get('enabled', False)
                    url = webhook_data.get('url', '')
                    events = webhook_data.get('events', [])
                    
                    print(f"   Habilitado: {'✅' if enabled else '❌'}")
                    print(f"   URL: {url}")
                    if events:
                        print(f"   Eventos: {', '.join(events[:3])}...")
                    
                    return enabled and 'host.docker.internal:8000' in url
                    
        except:
            continue
    
    print("❌ Não foi possível verificar o webhook")
    return False

def testar_webhook():
    """Envia mensagem de teste"""
    print(f"\n[5] Enviando mensagem de teste...")
    
    try:
        response = httpx.post(
            f"{EVOLUTION_URL}/message/sendText/{INSTANCE_NAME}",
            headers={
                "apikey": EVOLUTION_API_KEY,
                "Content-Type": "application/json"
            },
            json={
                "number": "556294129470",  # Seu número
                "text": "🔧 WEBHOOK CONFIGURADO!\n\nSistema pronto para uso.",
                "delay": 1000
            },
            timeout=30
        )
        
        if response.status_code in [200, 201]:
            print("✅ Mensagem de teste enviada!")
            return True
        else:
            print(f"❌ Erro ao enviar: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False

# EXECUTAR CONFIGURAÇÃO
if __name__ == "__main__":
    
    # 1. Verificar instância
    if not verificar_instancia():
        print("\n❌ Instância não encontrada ou não conectada!")
        print("Solução: Crie/conecte a instância primeiro")
        exit(1)
    
    # 2. Verificar se já está configurado
    if verificar_webhook():
        print("\n✅ Webhook já está configurado corretamente!")
        resposta = input("\nDeseja reconfigurar? (s/n): ").strip().lower()
        if resposta != 's':
            exit(0)
    
    # 3. Tentar configurar
    print("\n🔧 Tentando configurar webhook...")
    
    # Tentar v2 primeiro
    sucesso = configurar_webhook_v2()
    
    # Se v2 falhar, tentar v1
    if not sucesso:
        sucesso = configurar_webhook_v1()
    
    if sucesso:
        # Verificar se funcionou
        time.sleep(2)
        if verificar_webhook():
            print("\n✅ WEBHOOK CONFIGURADO COM SUCESSO!")
            
            # Testar
            resposta = input("\n📤 Deseja enviar mensagem de teste? (s/n): ").strip().lower()
            if resposta == 's':
                testar_webhook()
        else:
            print("\n⚠️ Webhook configurado mas verificação falhou")
    else:
        print("\n❌ Não foi possível configurar o webhook")
        print("\nPOSSÍVEIS SOLUÇÕES:")
        print("1. Verifique se o Evolution está atualizado")
        print("2. Configure manualmente no Evolution Manager")
        print("3. Reinicie o Evolution e tente novamente")
    
    print("\n" + "=" * 60)
    print("📝 PRÓXIMOS PASSOS:")
    print("1. Execute: python fernanda_v6.py")
    print("2. Acesse: http://localhost:8000")
    print("3. Envie mensagem de teste")
    print("=" * 60)
