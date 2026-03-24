import os
import asyncio
import google.generativeai as genai
from google.generativeai.types import content_types
from dotenv import load_dotenv

load_dotenv()

async def test_genai():
    genai.configure(api_key=os.environ["GEMINI_API_KEY"])
    
    # Try connecting to the Live API using the older package
    model = "models/gemini-2.0-flash-exp"
    client = genai.GenerativeModel(model)
    
    try:
        # Check if the connect method is available
        print(f"Connecting to {model}...")
        async with client.aio.live.connect() as session:
            print("Connected!")
            await session.send(input="Are you there?", end_of_turn=True)
            async for response in session.receive():
                print(f"Reply: {response.text}")
                break
    except AttributeError as e:
        print(f"aio.live.connect not found in this genai version: {e}")
    except Exception as e:
        print(f"Connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_genai())
