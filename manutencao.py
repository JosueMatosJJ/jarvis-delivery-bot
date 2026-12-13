import math
import sqlite3
from datetime import datetime

# --- CONFIGURAÇÕES DA SUA MOTO ---
INTERVALO_OLEO_KM = 3000  # Troca a cada 3.000 km
ALERTA_ANTES_KM = 200  # Avisar quando faltar 200 km
DB_NAME = 'delivery.db'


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


def _validar_km(km):
    """Retorna o KM como inteiro ou None se o valor for inválido."""
    numero = _parse_numero(km)
    if numero is None:
        return None
    if not math.isfinite(numero) or numero < 0 or not numero.is_integer():
        return None
    return int(numero)


def _validar_valor(valor):
    """Retorna um valor monetário não negativo ou None se for inválido."""
    numero = _parse_numero(valor)
    if numero is None:
        return None
    if not math.isfinite(numero) or numero < 0:
        return None
    return round(numero, 2)


def init_manutencao_db():
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()

        # Tabela de histórico (O Passado)
        c.execute('''CREATE TABLE IF NOT EXISTS historico_manutencao (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT,
            tipo TEXT,
            km_realizado INTEGER,
            valor REAL,
            proxima_troca_km INTEGER
        )''')

        # Tabela de status atual (O Presente)
        c.execute('''CREATE TABLE IF NOT EXISTS status_moto (
            id INTEGER PRIMARY KEY,
            km_atual INTEGER,
            data_atualizacao TEXT
        )''')

        # Cria o registro inicial se não existir
        c.execute(
            "INSERT OR IGNORE INTO status_moto (id, km_atual, data_atualizacao) VALUES (1, 0, '')"
        )


def _km_atual_registrado(conn):
    resultado = conn.execute(
        "SELECT km_atual FROM status_moto WHERE id = 1"
    ).fetchone()
    return resultado[0] if resultado and resultado[0] is not None else 0


def registrar_troca_oleo(km_no_momento, valor=0):
    km_no_momento = _validar_km(km_no_momento)
    valor = _validar_valor(valor)
    if km_no_momento is None:
        return "⚠️ Não registrei a troca: a quilometragem informada é inválida."
    if valor is None:
        return "⚠️ Não registrei a troca: o valor informado é inválido."

    with sqlite3.connect(DB_NAME) as conn:
        km_atual = _km_atual_registrado(conn)
        if km_no_momento < km_atual:
            return (
                f"⚠️ Não registrei a troca: {km_no_momento}km é menor que "
                f"a quilometragem já registrada ({km_atual}km)."
            )

        data_hoje = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        proxima_troca = km_no_momento + INTERVALO_OLEO_KM

        conn.execute('''INSERT INTO historico_manutencao
            (data, tipo, km_realizado, valor, proxima_troca_km)
            VALUES (?, ?, ?, ?, ?)''',
            (data_hoje, 'oleo', km_no_momento, valor, proxima_troca))
        conn.execute(
            "UPDATE status_moto SET km_atual = ?, data_atualizacao = ? WHERE id = 1",
            (km_no_momento, data_hoje),
        )

    return f"✅ Troca de óleo registrada aos {km_no_momento}km!\n📅 Próxima troca: {proxima_troca}km."


def atualizar_odometro_interno(novo_km):
    novo_km = _validar_km(novo_km)
    if novo_km is None:
        return False
    data_hoje = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_NAME) as conn:
        if novo_km < _km_atual_registrado(conn):
            return False
        conn.execute(
            "UPDATE status_moto SET km_atual = ?, data_atualizacao = ? WHERE id = 1",
            (novo_km, data_hoje),
        )
    return True


def verificar_saude_moto(novo_km):
    novo_km = _validar_km(novo_km)
    if novo_km is None:
        return "⚠️ Quilometragem inválida. Informe um número inteiro, por exemplo: 43000."

    with sqlite3.connect(DB_NAME) as conn:
        km_atual = _km_atual_registrado(conn)
        if novo_km < km_atual:
            return (
                f"⚠️ Não atualizei o KM: {novo_km}km é menor que "
                f"a quilometragem já registrada ({km_atual}km)."
            )

        data_hoje = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn.execute(
            "UPDATE status_moto SET km_atual = ?, data_atualizacao = ? WHERE id = 1",
            (novo_km, data_hoje),
        )
        resultado = conn.execute(
            "SELECT km_realizado, proxima_troca_km FROM historico_manutencao "
            "WHERE tipo = 'oleo' ORDER BY id DESC LIMIT 1"
        ).fetchone()

    if not resultado:
        return "⚠️ Nenhuma troca de óleo registrada ainda! Me avise quando trocar (Ex: 'Troquei o óleo km 43000')."

    ultimo_km, proxima_troca = resultado
    restante = proxima_troca - novo_km

    if restante < 0:
        return f"🚨 URGENTE: Passou {abs(restante)}km da troca! Troque AGORA."
    elif restante <= ALERTA_ANTES_KM:
        return f"⚠️ ATENÇÃO: Faltam só {restante}km para a troca."
    else:
        return f"👍 Moto OK. Faltam {restante}km para a troca."
