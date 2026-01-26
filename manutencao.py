import sqlite3
from datetime import datetime

# --- CONFIGURAÇÕES DA SUA MOTO ---
INTERVALO_OLEO_KM = 3000   # Troca a cada 3.000 km
ALERTA_ANTES_KM = 200      # Avisar quando faltar 200 km

DB_NAME = 'delivery.db'

def init_manutencao_db():
    conn = sqlite3.connect(DB_NAME)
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
    c.execute("INSERT OR IGNORE INTO status_moto (id, km_atual, data_atualizacao) VALUES (1, 0, '')")
    conn.commit()
    conn.close()

def registrar_troca_oleo(km_no_momento, valor):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    data_hoje = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    proxima_troca = km_no_momento + INTERVALO_OLEO_KM
    
    # Salva no histórico
    c.execute('''INSERT INTO historico_manutencao 
                 (data, tipo, km_realizado, valor, proxima_troca_km) 
                 VALUES (?, ?, ?, ?, ?)''', 
                 (data_hoje, 'oleo', km_no_momento, valor, proxima_troca))
    
    # Atualiza o odômetro atual
    atualizar_odometro_interno(km_no_momento)
    
    conn.commit()
    conn.close()
    return f"✅ Troca de óleo registrada aos {km_no_momento}km!\n📅 Próxima troca: {proxima_troca}km."

def atualizar_odometro_interno(novo_km):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    data_hoje = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("UPDATE status_moto SET km_atual = ?, data_atualizacao = ? WHERE id = 1", (novo_km, data_hoje))
    conn.commit()
    conn.close()

def verificar_saude_moto(novo_km):
    atualizar_odometro_interno(novo_km)
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Busca a última troca de óleo
    c.execute("SELECT km_realizado, proxima_troca_km FROM historico_manutencao WHERE tipo = 'oleo' ORDER BY id DESC LIMIT 1")
    resultado = c.fetchone()
    conn.close()
    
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
