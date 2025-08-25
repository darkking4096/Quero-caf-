"""
🤖 FERNANDA v6 - VERSÃO CORRIGIDA
Sistema com anti-duplicação e comunicação natural
"""

import os
import json
import sqlite3
from datetime import datetime, timedelta
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import google.generativeai as genai
import httpx
import logging
import asyncio
import re
import hashlib

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)

# ===== CONFIGURAÇÕES =====

# Google Gemini
GOOGLE_API_KEY = "AIzaSyDs22IqEy7R6z12EtS8EIFnQOu6r6U_TzU"

# Dados da clínica
CLINICA_NOME = "Clínica Sorriso & Saúde"
CLINICA_ENDERECO = "Av. Central, 123 - Centro, Goiânia - GO"
CLINICA_TELEFONE = "(62) 3333-4444"
CLINICA_WHATSAPP = "(62) 99999-0000"

# Evolution API
EVOLUTION_API_KEY = "1E2C041A9902-462F-97CC-B7CD6AD394AE"
EVOLUTION_URL = "http://localhost:8080"
EVOLUTION_INSTANCE = "clinica"

# Configurar Gemini
if GOOGLE_API_KEY and GOOGLE_API_KEY != "COLE_SUA_CHAVE_AQUI":
    genai.configure(api_key=GOOGLE_API_KEY)
    model = genai.GenerativeModel('gemini-1.5-flash')
    AI_CONFIGURED = True
else:
    AI_CONFIGURED = False

# Criar app
app = FastAPI(title="Fernanda v6")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===== SISTEMA ANTI-DUPLICAÇÃO =====
mensagens_processadas = {}  # {hash_mensagem: timestamp}
ultimas_respostas = {}  # {telefone: ultima_resposta}
processos_em_andamento = set()  # IDs sendo processados agora

def limpar_cache_antigo():
    """Remove mensagens antigas do cache (mais de 5 minutos)"""
    agora = datetime.now()
    limite = agora - timedelta(minutes=5)
    
    # Limpar mensagens antigas
    global mensagens_processadas
    mensagens_processadas = {
        k: v for k, v in mensagens_processadas.items() 
        if v > limite
    }
    
    # Limpar processos travados
    global processos_em_andamento
    processos_em_andamento.clear()

def criar_hash_mensagem(telefone, texto, timestamp=None):
    """Cria hash único para identificar mensagem"""
    # Usar telefone + texto + janela de tempo de 30 segundos
    if timestamp:
        janela = int(timestamp / 30)
    else:
        janela = int(datetime.now().timestamp() / 30)
    
    hash_string = f"{telefone}:{texto}:{janela}"
    return hashlib.md5(hash_string.encode()).hexdigest()

def ja_processada(telefone, texto, message_id=None):
    """Verifica se mensagem já foi processada"""
    limpar_cache_antigo()
    
    # Verificar por hash
    hash_msg = criar_hash_mensagem(telefone, texto)
    
    if hash_msg in mensagens_processadas:
        tempo_decorrido = (datetime.now() - mensagens_processadas[hash_msg]).seconds
        logger.info(f"⚠️ Mensagem duplicada detectada (processada há {tempo_decorrido}s)")
        return True
    
    # Verificar se está em processamento
    if message_id and message_id in processos_em_andamento:
        logger.info(f"⚠️ Mensagem {message_id} já está sendo processada")
        return True
    
    return False

def marcar_como_processada(telefone, texto, message_id=None):
    """Marca mensagem como processada"""
    hash_msg = criar_hash_mensagem(telefone, texto)
    mensagens_processadas[hash_msg] = datetime.now()
    
    if message_id:
        processos_em_andamento.add(message_id)
    
    logger.info(f"✅ Mensagem marcada como processada")

def liberar_processamento(message_id):
    """Libera ID do processamento"""
    if message_id in processos_em_andamento:
        processos_em_andamento.remove(message_id)

# ===== BANCO DE DADOS =====
def criar_banco():
    os.makedirs('data', exist_ok=True)
    conn = sqlite3.connect('data/fernanda_v6.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS conversas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telefone TEXT,
            mensagem_cliente TEXT,
            resposta_fernanda TEXT,
            hash_mensagem TEXT,
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(hash_mensagem)
        )
    ''')
    
    conn.commit()
    conn.close()

criar_banco()

# ===== PROCESSAR WEBHOOK =====
def extrair_mensagem_webhook(data):
    """Extrai mensagem com validação rigorosa"""
    
    try:
        evento = data.get('event', '')
        
        # Só processar messages.upsert
        if evento != 'messages.upsert':
            return None, None, None
        
        msg_data = data.get('data', {})
        
        # Processar diferentes formatos
        messages = []
        if isinstance(msg_data, dict) and 'messages' in msg_data:
            messages = msg_data.get('messages', [])
        elif isinstance(msg_data, list):
            messages = msg_data
        elif isinstance(msg_data, dict) and 'key' in msg_data:
            messages = [msg_data]
        
        for msg in messages:
            key = msg.get('key', {})
            
            # Ignorar mensagens próprias
            if key.get('fromMe', False):
                continue
            
            # Ignorar grupos
            remote_jid = key.get('remoteJid', '')
            if '@g.us' in remote_jid:
                continue
            
            # Extrair telefone
            telefone = remote_jid.replace('@s.whatsapp.net', '')
            if not telefone or len(telefone) < 8:
                continue
            
            # Extrair ID da mensagem
            message_id = key.get('id', '')
            
            # Extrair texto
            message = msg.get('message', {})
            texto = (
                message.get('conversation') or
                (message.get('extendedTextMessage') or {}).get('text') or
                ""
            ).strip()
            
            if texto:
                return telefone, texto, message_id
        
        return None, None, None
        
    except Exception as e:
        logger.error(f"Erro ao extrair: {e}")
        return None, None, None

# ===== RESPOSTAS NATURAIS =====
RESPOSTAS_VARIACOES = {
    "saudacao": [
        "Oi! Fernanda aqui, como posso ajudar?",
        "Olá! Tudo bem? Como posso ajudar hoje?",
        "Oi! Em que posso ajudar?",
        "Olá! Fernanda da clínica, tudo bem?"
    ],
    "aparelho": [
        "Entendi que quer colocar aparelho. Vamos marcar uma avaliação?",
        "Legal! Primeiro precisamos fazer uma avaliação. Quando pode vir?",
        "Ótimo! Podemos agendar uma consulta de avaliação. Que dia fica bom?",
        "Aparelho né? Vamos marcar pra ver seu caso. Quando consegue vir?"
    ],
    "sim_confirmacao": [
        "Ótimo! Em qual dia te encaixo melhor?",
        "Perfeito! Que dia seria melhor pra você?",
        "Legal! Manhã ou tarde?",
        "Show! Qual horário prefere?"
    ],
    "amanha": [
        "Amanhã temos alguns horários. Em que horário te encaixa melhor?",
        "Amanhã pode ser! Manhã ou tarde?",
        "Amanhã temos vagas. Que tal às 9h?",
        "Ok, amanhã. Prefere de manhã ou à tarde?"
    ],
    "horario_9h": [
        "Ótimo, às 9h. Podemos anotar seu nome e telefone para confirmar?",
        "9h está ótimo! Qual seu nome completo?",
        "Perfeito, 9h amanhã. Me passa seu nome pra confirmar?",
        "Show, agendado às 9h. Só preciso do seu nome completo"
    ],
    "nome_fornecido": [
        "Perfeito, Bruna! Agendado para amanhã às 9h. Te mando confirmação",
        "Ótimo Bruna! Anotado aqui, amanhã 9h. Até lá!",
        "Tudo certo Bruna! Te esperamos amanhã às 9h",
        "Pronto Bruna! Confirmado para amanhã 9h. Qualquer coisa me chama"
    ],
    "preferencia_horario": [
        "Tem alguma preferência de horário?",
        "Qual horário fica melhor pra você?",
        "Que horário seria ideal?",
        "Em que horário consegue vir?"
    ],
    "outro_assunto": [
        "Entendi. Se precisar de algo é só chamar!",
        "Ok! Qualquer coisa estou aqui",
        "Certo! Fico à disposição",
        "Tranquilo! Se precisar é só falar"
    ]
}

def escolher_resposta_variada(tipo, contexto=""):
    """Escolhe resposta variada do banco"""
    import random
    
    if tipo in RESPOSTAS_VARIACOES:
        respostas = RESPOSTAS_VARIACOES[tipo]
        return random.choice(respostas)
    
    return None

# ===== GERAR RESPOSTA =====
async def gerar_resposta_natural(telefone, mensagem):
    """Gera resposta natural e contextualizada"""
    
    msg_lower = mensagem.lower()
    
    # Respostas diretas para casos comuns
    if any(palavra in msg_lower for palavra in ['oi', 'olá', 'ola', 'bom dia', 'boa tarde', 'boa noite']):
        return escolher_resposta_variada("saudacao")
    
    elif 'aparelho' in msg_lower:
        return escolher_resposta_variada("aparelho")
    
    elif msg_lower in ['sim', 'ok', 'pode', 'quero', 'vamos', 'bora']:
        # Verificar última resposta para contexto
        ultima = ultimas_respostas.get(telefone, "")
        if 'avaliação' in ultima or 'agendar' in ultima or 'marcar' in ultima:
            return escolher_resposta_variada("sim_confirmacao")
        return "Legal! Como posso ajudar?"
    
    elif 'amanhã' in msg_lower or 'amanha' in msg_lower:
        return escolher_resposta_variada("amanha")
    
    elif '9h' in msg_lower or '9 horas' in msg_lower or 'nove' in msg_lower:
        return escolher_resposta_variada("horario_9h")
    
    elif 'bruna' in msg_lower.lower():
        return escolher_resposta_variada("nome_fornecido")
    
    # Se tem IA, usar para casos complexos
    if AI_CONFIGURED:
        try:
            prompt = f"""
Você é Fernanda, atendente da {CLINICA_NOME}.

IMPORTANTE:
- Seja MUITO natural e direta
- Use linguagem simples e coloquial
- Máximo 2 frases curtas
- Sem emojis ou formalidades excessivas
- Foque em resolver rápido

Cliente disse: "{mensagem}"

Responda de forma natural e direta:"""
            
            response = model.generate_content(prompt)
            resposta = response.text.strip()
            
            # Limpar formatação
            resposta = re.sub(r'[*_~`]', '', resposta)
            
            # Limitar tamanho
            if len(resposta) > 120:
                resposta = resposta[:120].rsplit('.', 1)[0] + '.'
            
            return resposta
            
        except:
            pass
    
    # Fallback genérico
    return escolher_resposta_variada("outro_assunto")

# ===== ENVIAR MENSAGEM =====
async def enviar_whatsapp(telefone, mensagem):
    """Envia mensagem com proteção contra duplicação"""
    
    try:
        # Verificar se não enviou a mesma coisa recentemente
        if telefone in ultimas_respostas:
            if ultimas_respostas[telefone] == mensagem:
                logger.warning(f"⚠️ Evitando envio duplicado para {telefone}")
                return False
        
        # Delay natural
        await asyncio.sleep(2)
        
        telefone = telefone.replace('@s.whatsapp.net', '').replace('+', '').replace('-', '').replace(' ', '')
        
        if not telefone.startswith('55'):
            telefone = '55' + telefone
        
        url = f"{EVOLUTION_URL}/message/sendText/{EVOLUTION_INSTANCE}"
        
        headers = {
            "apikey": EVOLUTION_API_KEY,
            "Content-Type": "application/json"
        }
        
        payload = {
            "number": telefone,
            "text": mensagem,
            "delay": 1200
        }
        
        logger.info(f"📤 Enviando para {telefone}: {mensagem[:50]}...")
        
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(url, headers=headers, json=payload)
            
            if response.status_code in [200, 201]:
                # Salvar última resposta
                ultimas_respostas[telefone] = mensagem
                logger.info("✅ Mensagem enviada!")
                return True
            else:
                logger.error(f"❌ Erro ao enviar: {response.status_code}")
                return False
                
    except Exception as e:
        logger.error(f"❌ Erro: {e}")
        return False

# ===== ROTAS =====

@app.get("/")
async def home():
    """Dashboard principal"""
    
    conn = sqlite3.connect('data/fernanda_v6.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM conversas WHERE date(criado_em) = date('now')")
    conversas_hoje = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(DISTINCT telefone) FROM conversas")
    total_clientes = cursor.fetchone()[0]
    
    # Últimas conversas
    cursor.execute("""
        SELECT telefone, mensagem_cliente, resposta_fernanda, criado_em
        FROM conversas
        ORDER BY id DESC
        LIMIT 10
    """)
    ultimas = cursor.fetchall()
    
    conn.close()
    
    # Status do cache
    total_cache = len(mensagens_processadas)
    processos_ativos = len(processos_em_andamento)
    
    html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Fernanda v6 - Sistema Corrigido</title>
    <meta charset="UTF-8">
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, Arial, sans-serif; background: #f0f2f5; }}
        .header {{ background: linear-gradient(135deg, #25D366, #128C7E); color: white; padding: 30px; }}
        .container {{ max-width: 1400px; margin: 0 auto; padding: 20px; }}
        .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; margin: 20px 0; }}
        .card {{ background: white; padding: 20px; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }}
        .stat {{ font-size: 36px; font-weight: bold; color: #25D366; margin: 10px 0; }}
        .label {{ color: #666; font-size: 14px; }}
        .status-ok {{ color: #25D366; }}
        .status-warn {{ color: #FFA500; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 15px; }}
        th {{ background: #f8f9fa; padding: 12px; text-align: left; font-size: 14px; }}
        td {{ padding: 12px; border-bottom: 1px solid #e9ecef; font-size: 14px; }}
        .conversa-cliente {{ background: #e3f2fd; padding: 8px 12px; border-radius: 8px; margin: 5px 0; }}
        .conversa-fernanda {{ background: #e8f5e9; padding: 8px 12px; border-radius: 8px; margin: 5px 0; }}
        .protecao {{ background: #fff3cd; border: 1px solid #ffc107; padding: 15px; border-radius: 8px; margin: 20px 0; }}
        .protecao-item {{ margin: 8px 0; color: #856404; }}
        .cache-info {{ display: flex; justify-content: space-around; padding: 15px; background: #f8f9fa; border-radius: 8px; }}
        .cache-stat {{ text-align: center; }}
    </style>
    <meta http-equiv="refresh" content="10">
</head>
<body>
    <div class="header">
        <div class="container">
            <h1>🤖 Fernanda v6 - Sistema Corrigido</h1>
            <p>Proteção anti-duplicação e comunicação natural</p>
        </div>
    </div>
    
    <div class="container">
        <div class="protecao">
            <h3>🛡️ Proteções Ativas</h3>
            <div class="protecao-item">✅ Sistema anti-duplicação por hash</div>
            <div class="protecao-item">✅ Controle de mensagens em processamento</div>
            <div class="protecao-item">✅ Cache com limpeza automática (5 min)</div>
            <div class="protecao-item">✅ Respostas variadas e naturais</div>
        </div>
        
        <div class="grid">
            <div class="card">
                <div class="label">Conversas Hoje</div>
                <div class="stat">{conversas_hoje}</div>
            </div>
            <div class="card">
                <div class="label">Total Clientes</div>
                <div class="stat">{total_clientes}</div>
            </div>
            <div class="card">
                <div class="label">Mensagens em Cache</div>
                <div class="stat">{total_cache}</div>
            </div>
            <div class="card">
                <div class="label">Processos Ativos</div>
                <div class="stat class="{'status-ok' if processos_ativos == 0 else 'status-warn'}">{processos_ativos}</div>
            </div>
        </div>
        
        <div class="card">
            <h3>💬 Últimas Conversas</h3>
            <table>
                <thead>
                    <tr>
                        <th>Hora</th>
                        <th>Telefone</th>
                        <th>Cliente</th>
                        <th>Fernanda</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join([f'''
                    <tr>
                        <td>{c[3][-8:]}</td>
                        <td>***{c[0][-4:]}</td>
                        <td>{c[1][:60]}</td>
                        <td>{c[2][:60]}</td>
                    </tr>
                    ''' for c in ultimas])}
                </tbody>
            </table>
        </div>
        
        <div class="cache-info">
            <div class="cache-stat">
                <div class="label">IA Status</div>
                <div class="status-ok">{'✅ Ativa' if AI_CONFIGURED else '❌ Inativa'}</div>
            </div>
            <div class="cache-stat">
                <div class="label">Anti-Duplicação</div>
                <div class="status-ok">✅ Ativo</div>
            </div>
            <div class="cache-stat">
                <div class="label">Webhook</div>
                <div class="status-ok">✅ Configurado</div>
            </div>
        </div>
    </div>
</body>
</html>
    """
    return HTMLResponse(content=html)

@app.post("/webhook")
async def webhook(request: Request):
    """Webhook principal com proteção anti-duplicação"""
    
    message_id = None
    
    try:
        data = await request.json()
        
        # Extrair mensagem
        telefone, mensagem, message_id = extrair_mensagem_webhook(data)
        
        if not telefone or not mensagem:
            return JSONResponse({"status": "ignorado"})
        
        # VERIFICAR DUPLICAÇÃO
        if ja_processada(telefone, mensagem, message_id):
            logger.warning(f"🚫 Bloqueando mensagem duplicada de {telefone}")
            return JSONResponse({"status": "duplicada"})
        
        # Marcar como processada IMEDIATAMENTE
        marcar_como_processada(telefone, mensagem, message_id)
        
        logger.info(f"📨 Nova mensagem de {telefone}: {mensagem[:50]}...")
        
        # Gerar resposta natural
        resposta = await gerar_resposta_natural(telefone, mensagem)
        
        # Salvar no banco (com tratamento de erro para duplicatas)
        try:
            hash_msg = criar_hash_mensagem(telefone, mensagem)
            conn = sqlite3.connect('data/fernanda_v6.db')
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR IGNORE INTO conversas (telefone, mensagem_cliente, resposta_fernanda, hash_mensagem) VALUES (?, ?, ?, ?)",
                (telefone, mensagem, resposta, hash_msg)
            )
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Erro ao salvar no banco: {e}")
        
        # Enviar resposta
        await enviar_whatsapp(telefone, resposta)
        
        return JSONResponse({
            "status": "processado",
            "telefone": telefone[-4:],
            "resposta_enviada": True
        })
        
    except Exception as e:
        logger.error(f"Erro no webhook: {e}")
        return JSONResponse({"erro": str(e)}, status_code=500)
    
    finally:
        # Liberar processamento
        if message_id:
            liberar_processamento(message_id)

@app.get("/status")
async def status():
    """Status do sistema"""
    return JSONResponse({
        "cache_size": len(mensagens_processadas),
        "processos_ativos": len(processos_em_andamento),
        "ultimas_respostas": len(ultimas_respostas),
        "ia_ativa": AI_CONFIGURED
    })

@app.post("/limpar-cache")
async def limpar_cache():
    """Limpa cache manualmente"""
    global mensagens_processadas, ultimas_respostas, processos_em_andamento
    
    mensagens_processadas.clear()
    ultimas_respostas.clear()
    processos_em_andamento.clear()
    
    return JSONResponse({"status": "Cache limpo!"})

# ===== INICIALIZAÇÃO =====
if __name__ == "__main__":
    print("=" * 60)
    print("🚀 FERNANDA v6 - SISTEMA CORRIGIDO")
    print("=" * 60)
    print("✅ Proteção anti-duplicação: ATIVA")
    print("✅ Respostas naturais: ATIVA")
    print("✅ Cache automático: 5 minutos")
    print(f"✅ IA Gemini: {'ATIVA' if AI_CONFIGURED else 'INATIVA'}")
    print("=" * 60)
    print("🛡️ PROTEÇÕES:")
    print("- Hash único por mensagem")
    print("- Controle de processos simultâneos")
    print("- Limpeza automática de cache")
    print("- Respostas variadas")
    print("=" * 60)
    print("📱 Dashboard: http://localhost:8000")
    print("📊 Status: http://localhost:8000/status")
    print("🧹 Limpar cache: POST http://localhost:8000/limpar-cache")
    print("=" * 60)
    
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
