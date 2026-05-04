import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()

def test_api_key():
    key = os.getenv("GEMINI_API_KEY")
    print(f"Probando API Key: {key[:10]}...")
    try:
        genai.configure(api_key=key)
        # Probamos con el modelo más básico posible
        model = genai.GenerativeModel('gemini-1.5-flash-8b')
        response = model.generate_content("Hola")
        print(f"✅ ÉXITO API KEY: {response.text}")
    except Exception as e:
        print(f"❌ FALLO API KEY: {e}")

if __name__ == "__main__":
    test_api_key()
