import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("❌ ERRO: Chave não encontrada no .env")
    exit()

genai.configure(api_key=api_key)

# Lista de todos os nomes possíveis para testar
candidatos = [
    "gemini-1.5-flash",
    "gemini-1.5-flash-latest",
    "gemini-1.5-flash-001",
    "gemini-1.5-pro",
    "gemini-1.0-pro",
    "gemini-pro",
    "gemini-1.0-pro-latest"
]

print(f"🔫 Iniciando caçada com a chave: {api_key[:5]}... (oculto)")
print("-" * 30)

for modelo_nome in candidatos:
    print(f"👉 Testando: '{modelo_nome}' ... ", end="")
    try:
        model = genai.GenerativeModel(modelo_nome)
        response = model.generate_content("Teste de conexão.")
        print("✅ SUCESSO! FUNCIONOU!")
        print("-" * 30)
        print(f"🏆 O VENCEDOR É: {modelo_nome}")
        print(f"⚠️ Copie e cole essa linha no seu jarvis_delivery.py:")
        print(f"model = genai.GenerativeModel('{modelo_nome}')")
        print("-" * 30)
        break # Para no primeiro que funcionar
    except Exception as e:
        if "404" in str(e):
            print("❌ Não encontrado (404)")
        elif "429" in str(e):
            print("❌ Sem cota gratuita (429)")
        else:
            print(f"❌ Erro: {str(e)[:50]}...")
