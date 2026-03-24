import asyncio
import os
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

async def test_model(model_name, version="v1alpha"):
    print(f"Testing {model_name} ({version})...")
    client = genai.Client(
        api_key=os.getenv("GEMINI_API_KEY"),
        http_options={"api_version": version}
    )
    
    config = types.LiveConnectConfig(
        response_modalities=["TEXT"],
    )
    
    try:
        async with client.aio.live.connect(model=model_name, config=config) as session:
            print(f"✅ SUCCESS: {model_name} ({version}) connected!")
            return True
    except Exception as e:
        print(f"❌ FAIL: {model_name} - {str(e)}")
        return False

async def main():
    models_to_test = [
        ("gemini-2.0-flash-exp", "v1alpha"),
        ("gemini-2.0-flash-exp-0205", "v1alpha"),
        ("gemini-2.0-flash", "v1alpha"),
        ("gemini-2.5-flash", "v1alpha"),
        ("gemini-2.5-flash-native-audio", "v1alpha"),
        ("models/gemini-2.5-flash", "v1alpha"),
        ("gemini-2.5-flash", "v1"),
        ("gemini-2.0-flash-exp", "v1"),
        ("gemini-2.0-flash-exp-0205", "v1"),
        ("gemini-2.0-flash", "v1"),
        ("gemini-exp-1206", "v1alpha")
    ]
    
    for model, ver in models_to_test:
        success = await test_model(model, ver)
        if success:
            break

if __name__ == "__main__":
    asyncio.run(main())
