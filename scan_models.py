import asyncio
import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

def find_live_api_models():
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    
    print("Scanning models...")
    for model in client.models.list():
        methods = getattr(model, "supported_generation_methods", [])
        if "bidiGenerateContent" in methods:
            print(f"FOUND: {model.name}")

if __name__ == "__main__":
    find_live_api_models()
