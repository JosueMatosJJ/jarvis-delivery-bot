import asyncio
import json
import logging
import math
import os
import sqlite3
import threading
import time

import schedule
from dotenv import load_dotenv
from google import genai
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters

import manutencao

# --- CONFIGURAÇÃO INICIAL ---
load_dotenv()

TOKEN = os.getenv("TELEGRAM_TOKEN")
API_KEY = os.getenv("GEMINI_API_KEY")
MEU_ID_STR = os.getenv("MEU_ID_TELEGRAM")

# Define o modelo que funcionou para você
MODELO_USADO = "gemini-flash-lite-latest"

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def _carregar_meu_id():
    try:
        return int(MEU_ID_STR)
    except (TypeError, ValueError):
        return None


MEU_ID = _carregar_meu_id()

if not TOKEN or not API_KEY or MEU_ID is None:
    print("❌ ERRO: confira TELEGRAM_TOKEN, GEMINI_API_KEY e MEU_ID_TELEGRAM no .env")
    raise SystemExit(1)

# --- CLIENTE DA NOVA LIB ---
try:
    client = genai.Client(api_key=API_KEY)
except Exception:
    logger.exception("Erro ao configurar API do Google")
    raise SystemExit(1)


# --- VALIDAÇÃO DOS DADOS DA IA ---
def _parse_numero(valor):
    if isinstance(valor, bool):
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    if not isinstance(valor, str):
        return None

    texto = valor.strip().replace('R$', '').replace(' ', '')
    if ',' in texto:
        texto = texto.replace('.', '').replace(',', '.')
    elif texto.count('.') == 1:
        inteiro, decimal = texto.split('.')
        if len(decimal) == 3 and inteiro.lstrip('-').isdigit():
            texto = inteiro + decimal
    elif '.' in texto:
        texto = texto.replace('.', '')

    try:
        return float(texto)
    except ValueError:
        return None


def _validar_valor(valor, permitir_zero=False):
    numero = _parse_numero(valor)
    if numero is None or not math.isfinite(numero):
        return None
    if numero < 0 or (numero == 0 and not permitir_zero):
        return None
    return round(numero, 2)


def _validar_km(km):
    numero = _parse_numero(km)
    if numero is None or not math.isfinite(numero):
        return None
    if numero < 0 or not numero.is_integer():
        return None
    return int(numero)


def _formatar_reais(valor):
    return f"R$ {valor:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')


# --- BANCO DE DADOS ---
def init_db():
    with sqlite3.connect('delivery.db') as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS financeiro
            (data TEXT, tipo TEXT, valor REAL, descricao TEXT)''')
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
            contents=conteudos,
        )
        texto_limpo = (response.text or '').replace('```json', '').replace('```', '').strip()
        dados = json.loads(texto_limpo)
        if not isinstance(dados, dict):
            raise ValueError("A IA não retornou um objeto JSON")
        return dados
    except Exception:
        logger.exception("Erro ao processar mensagem com a IA")
        return {
            "intencao": "CHAT",
            "resposta": "Não consegui interpretar sua mensagem agora. Tente novamente.",
        }


# --- EXECUTAR AÇÃO (Baseado no JSON) ---
async def executar_acao(update, context, dados):
    if not isinstance(dados, dict):
        await update.message.reply_text(
            "Não consegui interpretar sua mensagem agora. Tente novamente."
        )
        return

    intencao = str(dados.get('intencao', '')).strip().upper()

    if intencao == 'FINANCEIRO':
        tipo = str(dados.get('tipo', '')).strip().lower()
        valor = _validar_valor(dados.get('valor'))
        descricao = str(dados.get('descricao') or 'sem descrição').strip()

        if tipo not in ('gasto', 'ganho') or valor is None:
            await update.message.reply_text(
                "Não registrei: não consegui confirmar se foi gasto ou ganho, "
                "ou o valor informado é inválido."
            )
            return

        with sqlite3.connect('delivery.db') as conn:
            conn.execute(
                "INSERT INTO financeiro (data, tipo, valor, descricao) "
                "VALUES (datetime('now', 'localtime'), ?, ?, ?)",
                (tipo, valor, descricao),
            )

        await update.message.reply_text(
            f"💰 {tipo.upper()} registrado!\n{_formatar_reais(valor)}\n({descricao})"
        )

    elif intencao == 'ATUALIZAR_KM':
        km = _validar_km(dados.get('km'))
        if km is None:
            await update.message.reply_text(
                "Não atualizei o KM: a quilometragem informada é inválida."
            )
            return
        msg = manutencao.verificar_saude_moto(km)
        await update.message.reply_text(msg)

    elif intencao == 'TROCA_OLEO':
        km = _validar_km(dados.get('km'))
        valor = _validar_valor(dados.get('valor', 0), permitir_zero=True)
        if km is None or valor is None:
            await update.message.reply_text(
                "Não registrei a troca de óleo: quilometragem ou valor inválido."
            )
            return
        msg = manutencao.registrar_troca_oleo(km, valor)
        await update.message.reply_text(msg)

    elif intencao == 'CHAT':
        resposta = str(dados.get('resposta') or '').strip()
        await update.message.reply_text(
            resposta or "Não consegui interpretar sua mensagem agora. Tente novamente."
        )

    else:
        await update.message.reply_text(
            "Não entendi o que você quer registrar. Tente dizer de outro jeito."
        )


def _usuario_autorizado(update):
    return bool(
        update.effective_user
        and update.message
        and update.effective_user.id == MEU_ID
    )


# --- HANDLERS (TELEGRAM) ---
async def receber_texto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _usuario_autorizado(update):
        return

    await context.bot.send_chat_action(chat_id=MEU_ID, action="typing")
    try:
        dados = await asyncio.to_thread(processar_com_gemini, update.message.text)
        await executar_acao(update, context, dados)
    except Exception:
        logger.exception("Erro ao processar mensagem de texto")
        await update.message.reply_text(
            "Deu erro ao processar sua mensagem. Nada foi registrado."
        )


async def receber_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not _usuario_autorizado(update) or not update.message.voice:
        return

    await update.message.reply_text("🎤 Ouvindo...")
    await context.bot.send_chat_action(chat_id=MEU_ID, action="record_voice")

    caminho_arquivo = f"temp_audio_{update.message.id}.ogg"
    arquivo_google = None
    try:
        # 1. Baixa o arquivo do Telegram
        arquivo_telegram = await context.bot.get_file(update.message.voice.file_id)
        await arquivo_telegram.download_to_drive(caminho_arquivo)

        # 2. Sobe para o Google (Files API)
        arquivo_google = await asyncio.to_thread(
            client.files.upload,
            file=caminho_arquivo,
            config={'mime_type': 'audio/ogg'},
        )

        # 3. Processa
        dados = await asyncio.to_thread(processar_com_gemini, arquivo_google)

        # 4. Responde
        await executar_acao(update, context, dados)
    except Exception:
        logger.exception("Erro ao processar áudio")
        await update.message.reply_text(
            "Deu erro ao processar o áudio. Nada foi registrado."
        )
    finally:
        # 5. Limpeza local e no Google, mesmo se algo falhar
        if os.path.exists(caminho_arquivo):
            os.remove(caminho_arquivo)
        if arquivo_google is not None and getattr(arquivo_google, 'name', None):
            try:
                await asyncio.to_thread(client.files.delete, name=arquivo_google.name)
            except Exception:
                logger.exception("Não foi possível apagar o áudio enviado ao Google")


# --- AGENDAMENTO ---
async def check_diario(app):
    try:
        await app.bot.send_message(
            chat_id=MEU_ID,
            text="☀️ Bom dia! Qual o KM inicial de hoje?",
        )
    except Exception:
        logger.exception("Erro ao enviar lembrete diário")


def run_schedule(app):
    schedule.every().day.at("08:00").do(
        lambda: app.create_task(check_diario(app))
    )
    while True:
        schedule.run_pending()
        time.sleep(10)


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
