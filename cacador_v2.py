from google import genai
import os
from dotenv import load_dotenv

# Carrega a chave
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    print("❌ ERRO CRÍTICO: Chave não encontrada no .env")
    exit()

# Configura o cliente da NOVA biblioteca
try:
    client = genai.Client(api_key=API_KEY)
except Exception as e:
    print(f"❌ Erro ao iniciar cliente: {e}")
    exit()

# Lista de suspeitos para testar (do mais novo para o mais velho)
candidatos = [
    "gemini-1.5-flash",
    "gemini-1.5-flash-001",
    "gemini-1.5-flash-002",
    "gemini-1.5-flash-8b",
    "gemini-2.0-flash-exp",
    "gemini-1.0-pro",
    "gemini-pro"
]

print(f"🕵️ Iniciando caçada com a NOVA BIBLIOTECA...")
print("-" * 40)

for modelo in candidatos:
    print(f"👉 Testando: '{modelo}' ... ", end="")
    try:
        # Tenta gerar um texto simples
        response = client.models.generate_content(
            model=modelo,
            contents="Apenas responda OK."
        )
        print("✅ SUCESSO! FUNCIONOU!")
        print("-" * 40)
        print(f"🏆 O VENCEDOR É: {modelo}")
        print("-" * 40)
        print(f"⚠️ COMO ARRUMAR SEU ROBÔ:")
        print(f"Abra o jarvis_delivery.py e mude a linha do model para:")
        print(f'model="{modelo}"')
        print("-" * 40)
        break # Para no primeiro que funcionar
    except Exception as e:
        msg = str(e)
        if "404" in msg:
            print("❌ Não encontrado (404)")
        elif "429" in msg:
            print("❌ Sem cota/Bloqueado (429)")
        else:
            print(f"❌ Erro estranho: {msg[:20]}...")
