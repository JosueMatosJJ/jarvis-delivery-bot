import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

print("🔍 Perguntando ao Google quais modelos estão liberados para você...")

try:
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            print(f"✅ NOME CORRETO: {m.name}")
except Exception as e:
    print(f"❌ Erro de conexão: {e}")
