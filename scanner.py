from google import genai
import os
from dotenv import load_dotenv

load_dotenv()

print("🔌 Conectando ao Google...")
try:
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    print("📋 LISTA OFICIAL DE MODELOS DISPONÍVEIS PARA VOCÊ:")
    print("="*50)

    # Pede a lista oficial pro servidor
    for m in client.models.list():
        # Mostra tudo, mesmo os que a gente não conhece
        print(f"👉 {m.name}")

    print("="*50)

except Exception as e:
    print(f"❌ Erro grave de conexão: {e}")
