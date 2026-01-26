import os
import sqlite3
import schedule
import time
import threading
import json
import logging
import pathlib
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
from google import genai
import manutencao

# --- CONFIGURAÇÃO INICIAL ---
load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")
API_KEY = os.getenv("GEMINI_API_KEY")
MEU_ID_STR = os.getenv("MEU_ID_TELEGRAM")

# Define o modelo que funcionou para você
MODELO_USADO = "gemini-flash-lite-latest" 

if MEU_ID_STR:
    MEU_ID = int(MEU_ID_STR)
else:
    print("❌ ERRO: ID do Telegram não encontrado no .env")
    exit()

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# --- CLIENTE DA NOVA LIB ---
try:
    client = genai.Client(api_key=API_KEY)
except Exception as e:
    print(f"❌ Erro ao configurar API do Google: {e}")
    exit()

# --- BANCO DE DADOS ---
def init_db():
    conn = sqlite3.connect('delivery.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS financeiro
                 (data TEXT, tipo TEXT, valor REAL, descricao TEXT)''')
    conn.commit()
    conn.close()
    manutencao.init_manutencao_db()

# --- INTELIGÊNCIA (TEXTO E ÁUDIO) ---
def processar_com_gemini(conteudo_usuario):
    # O prompt do sistema (As regras do jogo)
    prompt_sistema = """
    Você é o Jarvis, assistente de um entregador.
    Se receber ÁUDIO: Transcreva mentalmente e extraia a intenção.
    Se receber TEXTO: Analise a intenção.
    
    Retorne APENAS um JSON (sem markdown).
    
    Cenários:
    1. Gasto/Ganho: {{"intencao": "FINANCEIRO", "tipo": "gasto" ou "ganho", "valor": 0.00, "descricao": "resumo"}}
    2. Troca de óleo: {{"intencao": "TROCA_OLEO", "km": 00000, "valor": 0.00}}
    3. Atualizar KM: {{"intencao": "ATUALIZAR_KM", "km": 00000}}
    4. Conversa: {{"intencao": "CHAT", "resposta": "Sua resposta curta e parceira"}}
    """
    
    try:
        # Monta a lista de conteúdos (pode ter arquivo de áudio ou só texto)
        conteudos = [prompt_sistema]
        
        if isinstance(conteudo_usuario, str):
            conteudos.append(f"Usuário disse: {conteudo_usuario}")
        else:
            # Se for objeto de arquivo (áudio)
            conteudos.append(conteudo_usuario)
            conteudos.append("Analise este áudio enviado pelo usuário.")

        response = client.models.generate_content(
            model=MODELO_USADO,
            contents=conteudos
        )
        
        texto_limpo = response.text.replace('```json', '').replace('```', '').strip()
        return json.loads(texto_limpo)
    
    except Exception as e:
        print(f"Erro na IA: {e}")
        return {"intencao": "CHAT", "resposta": f"Deu erro ao processar: {str(e)}"}

# --- EXECUTAR AÇÃO (Baseado no JSON) ---
async def executar_acao(update, context, dados):
    if dados['intencao'] == 'FINANCEIRO':
        conn = sqlite3.connect('delivery.db')
        c = conn.cursor()
        c.execute("INSERT INTO financeiro (data, tipo, valor, descricao) VALUES (datetime('now', 'localtime'), ?, ?, ?)", 
                  (dados['tipo'], dados['valor'], dados['descricao']))
        conn.commit()
        conn.close()
        await update.message.reply_text(f"💰 {dados['tipo'].upper()} registrado!\nR$ {dados['valor']}\n({dados['descricao']})")

    elif dados['intencao'] == 'ATUALIZAR_KM':
        msg = manutencao.verificar_saude_moto(dados['km'])
        await update.message.reply_text(msg)
        
    elif dados['intencao'] == 'TROCA_OLEO':
        valor = dados.get('valor', 0)
        msg = manutencao.registrar_troca_oleo(dados['km'], valor)
        await update.message.reply_text(msg)
        
    elif dados['intencao'] == 'CHAT':
        await update.message.reply_text(dados['resposta'])

# --- HANDLERS (TELEGRAM) ---
async def receber_texto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != MEU_ID: return
    
    await context.bot.send_chat_action(chat_id=MEU_ID, action="typing")
    dados = processar_com_gemini(update.message.text)
    await executar_acao(update, context, dados)

async def receber_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != MEU_ID: return

    await update.message.reply_text("🎤 Ouvindo...")
    await context.bot.send_chat_action(chat_id=MEU_ID, action="record_voice")

    try:
        # 1. Baixa o arquivo do Telegram
        arquivo_telegram = await context.bot.get_file(update.message.voice.file_id)
        caminho_arquivo = f"temp_audio_{update.message.id}.ogg"
        await arquivo_telegram.download_to_drive(caminho_arquivo)
        
        # 2. Sobe para o Google (Files API)
        arquivo_google = client.files.upload(
            file=caminho_arquivo,
            config={'mime_type': 'audio/ogg'}
        )
        
        # 3. Processa
        dados = processar_com_gemini(arquivo_google)
        
        # 4. Limpeza (apaga do PC para não encher o HD)
        os.remove(caminho_arquivo)
        
        # 5. Responde
        await executar_acao(update, context, dados)

    except Exception as e:
        await update.message.reply_text(f"Erro no áudio: {e}")

# --- AGENDAMENTO ---
async def check_diario(app):
    try:
        await app.bot.send_message(chat_id=MEU_ID, text="☀️ Bom dia! Qual o KM inicial de hoje?")
    except: pass

def run_schedule(app):
    schedule.every().day.at("08:00").do(lambda: app.create_task(check_diario(app)))
    while True:
        schedule.run_pending()
        time.sleep(60)

# --- MAIN ---
if __name__ == '__main__':
    init_db()
    print(f"🤖 JARVIS (TEXTO + ÁUDIO) INICIADO NO MODELO: {MODELO_USADO}")
    
    app = ApplicationBuilder().token(TOKEN).build()
    
    # Handler de Texto
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), receber_texto))
    # Handler de Áudio (Voz)
    app.add_handler(MessageHandler(filters.VOICE, receber_audio))
    
    threading.Thread(target=run_schedule, args=(app,), daemon=True).start()
    app.run_polling()
