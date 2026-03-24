import asyncio
import websockets
import json
import base64
import time
import wave

async def test_websocket_audio():
    uri = "ws://localhost:8080/ws"
    
    try:
        async with websockets.connect(uri) as websocket:
            print("Connected to WebSocket backend.")
            
            # Send an initial connect message if needed (our backend doesn't explicitly require one, but good practice)
            
            # Generate a 1-second silent PCM audio chunk (16kHz, 1 channel, 16-bit) just to see if the 1008 error happens
            sample_rate = 16000
            duration_secs = 2
            num_samples = sample_rate * duration_secs
            
            # Create a simple sine wave instead of silence so it might transcribe something or at least process it
            import math
            import struct
            
            # 440Hz sine wave
            audio_data = bytearray()
            for i in range(num_samples):
                value = int(32767.0 * math.sin(2.0 * math.pi * 440.0 * i / sample_rate))
                audio_data.extend(struct.pack('<h', value))
                
            print(f"Generated {len(audio_data)} bytes of audio data.")
            
            # Break into 0.5s chunks
            chunk_size = sample_rate * 2  # 2 bytes per sample (16-bit)
            chunks = [audio_data[i:i + chunk_size] for i in range(0, len(audio_data), chunk_size)]
            
            print(f"Sending {len(chunks)} audio chunks...")
            for i, chunk in enumerate(chunks):
                encoded = base64.b64encode(chunk).decode('utf-8')
                await websocket.send(json.dumps({
                    "type": "audio",
                    "data": encoded
                }))
                print(f"Sent chunk {i+1}")
                await asyncio.sleep(0.5)
            
            # Wait for responses
            print("Waiting for transcript...")
            
            # Set a timeout for receiving
            end_time = time.time() + 10
            while time.time() < end_time:
                try:
                    # Wait for a single message with a short timeout
                    response_json = await asyncio.wait_for(websocket.recv(), timeout=2.0)
                    response = json.loads(response_json)
                    print(f"Received update from backend:\n{json.dumps(response, indent=2)}")
                except asyncio.TimeoutError:
                    print("Still waiting...")
                except Exception as e:
                    print(f"Error receiving: {e}")
                    break
                    
    except Exception as e:
        print(f"WebSocket connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_websocket_audio())
