import asyncio
import websockets
import json
import base64
import os
import time
import math
import struct
from dotenv import load_dotenv

load_dotenv()

async def test_raw_websocket():
    api_key = os.environ["GEMINI_API_KEY"]
    model = "models/gemini-2.0-flash-exp-0205" # or gemini-2.0-flash
    HOST = "generativelanguage.googleapis.com"
    uri = f"wss://{HOST}/ws/google.ai.generativelanguage.v1alpha.GenerativeService.BidiGenerateContent?key={api_key}"
    
    print(f"Connecting to {uri[:70]}...")
    
    try:
        async with websockets.connect(uri) as ws:
            print("Connected!")
            
            # 1. Send Setup payload
            setup_payload = {
                "setup": {
                    "model": model,
                    "generationConfig": {
                        "responseModalities": ["TEXT", "AUDIO"],
                        "speechConfig": {
                            "voiceConfig": {
                                "prebuiltVoiceConfig": {
                                    "voiceName": "Puck"
                                }
                            }
                        }
                    },
                    "systemInstruction": {
                        "parts": [{"text": "You are a helpful assistant. Just say 'I hear you' when you get audio."}]
                    }
                }
            }
            await ws.send(json.dumps(setup_payload))
            print("Setup sent. Waiting for setupComplete...")
            
            # Wait for setup complete
            response = await ws.recv()
            print(f"Server response: {response}")
            
            # 2. Send Audio payload (sine wave 440hz)
            print("Sending audio data...")
            sample_rate = 16000
            duration_secs = 2
            num_samples = sample_rate * duration_secs
            
            audio_data = bytearray()
            for i in range(num_samples):
                value = int(32767.0 * math.sin(2.0 * math.pi * 440.0 * i / sample_rate))
                audio_data.extend(struct.pack('<h', value))
            
            chunk_size = sample_rate * 2
            chunks = [audio_data[i:i + chunk_size] for i in range(0, len(audio_data), chunk_size)]
            
            for chunk in chunks:
                encoded = base64.b64encode(chunk).decode('utf-8')
                media_payload = {
                    "realtimeInput": {
                        "mediaChunks": [{
                            "mimeType": "audio/pcm;rate=16000",
                            "data": encoded
                        }]
                    }
                }
                await ws.send(json.dumps(media_payload))
                await asyncio.sleep(0.5)
                
            print("Audio sent. Waiting for response...")
            
            # Set a timeout for receiving
            end_time = time.time() + 10
            while time.time() < end_time:
                try:
                    msg = await asyncio.wait_for(ws.recv(), timeout=2.0)
                    print(f"Update: {msg}")
                except asyncio.TimeoutError:
                    print("Still waiting...")
                except Exception as e:
                    print(f"Error receiving: {e}")
                    break
                    
    except Exception as e:
        print(f"WebSocket connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_raw_websocket())
