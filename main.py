import asyncio
import json
import os
import base64
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(
    api_key=GEMINI_API_KEY,
)
MODEL = "gemini-2.0-flash"

SYSTEM_PROMPT = """You are MeetMind, a real-time AI meeting co-pilot.

Listen to the meeting audio carefully and after each response, output ONLY a valid JSON object with this exact structure:
{
  "transcript": "verbatim text of what was just said",
  "action_items": ["list of action items detected, empty if none"],
  "decisions": ["list of decisions made, empty if none"],
  "response": "your spoken reply if the user asked you a direct question, otherwise empty string"
}

Rules:
- Action items always include WHO should do WHAT (e.g. "John will send the report by Friday")
- Decisions are clear outcomes agreed upon (e.g. "Team decided to launch in Q2")
- If user says 'Hey MeetMind' or asks you a question directly, fill the response field
- Never include anything outside the JSON object
"""

@app.get("/")
async def root():
    return {"status": "MeetMind backend is running"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("Client connected")

    try:
        # Buffer to hold incoming audio chunks from frontend
        audio_buffer = bytearray()
        
        while True:
            try:
                data = await websocket.receive_text()
                msg = json.loads(data)
                
                if msg["type"] == "audio":
                    # Append base64 audio to buffer
                    audio_bytes = base64.b64decode(msg["data"])
                    audio_buffer.extend(audio_bytes)
                    
                    # Process every ~2 seconds of audio at 16kHz 16-bit (64000 bytes = 2s)
                    if len(audio_buffer) >= 64000:
                        chunk_to_process = bytes(audio_buffer)
                        audio_buffer = bytearray() # Reset buffer
                        
                        prompt = SYSTEM_PROMPT + "\n\nHere is a 2-second audio chunk from the meeting. Transcribe what you hear and identify action items or decisions. If it's silence or noise, return an empty transcript and arrays."
                        
                        # Run blocking network call in thread
                        def call_gemini():
                            try:
                                return client.models.generate_content(
                                    model=MODEL,
                                    contents=[
                                        prompt,
                                        types.Part.from_bytes(data=chunk_to_process, mime_type='audio/pcm;rate=16000')
                                    ]
                                )
                            except Exception as api_err:
                                print(f"Gemini API Error: {api_err}")
                                return type('obj', (object,), {'text': f'{{"transcript": "[Error: API Rate Limit hit]", "action_items": [], "decisions": []}}'})
                        response = await asyncio.to_thread(call_gemini)
                                                
                        if response.text:
                            text = response.text.strip()
                            if text.startswith("```"):
                                text = text.split("```")[1]
                                if text.startswith("json"):
                                    text = text[4:]
                            try:
                                parsed = json.loads(text)
                                # Only send if transcript is not empty
                                if parsed.get("transcript", "").strip():
                                    await websocket.send_text(json.dumps({
                                        "type": "update",
                                        "data": parsed
                                    }))
                            except json.JSONDecodeError:
                                pass
                                
                elif msg["type"] == "text":
                    # Handle manual interrupt text
                    prompt = SYSTEM_PROMPT + f"\n\nThe user typed this question: {msg['data']} - Please answer it as MeetMind."
                    def call_gemini_text():
                        return client.models.generate_content(
                            model=MODEL,
                            contents=[prompt]
                        )
                    response = await asyncio.to_thread(call_gemini_text)
                    
                    if response.text:
                        text = response.text.strip()
                        if text.startswith("```"):
                            text = text.split("```")[1]
                            if text.startswith("json"):
                                text = text[4:]
                        try:
                            parsed = json.loads(text)
                            await websocket.send_text(json.dumps({
                                "type": "update",
                                "data": parsed
                            }))
                        except json.JSONDecodeError:
                            pass
                            
            except WebSocketDisconnect:
                print("Client disconnected")
                break
            except Exception as e:
                print(f"Loop error: {e}")
                
    except Exception as e:
        print(f"Session error: {e}")
        try:
            await websocket.send_text(json.dumps({"type": "error", "message": str(e)}))
        except:
            pass
