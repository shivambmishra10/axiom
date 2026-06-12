import asyncio
import websockets
import json

async def test_flow():
    uri = "ws://localhost:8080/ws"
    async with websockets.connect(uri) as ws:
        await ws.send(json.dumps({
            "type": "message",
            "model": "gemini-3.5-flash",
            "content": "add a new enum value TEST_FULL_FLOW to settlement.py"
        }))
        
        while True:
            try:
                resp = await asyncio.wait_for(ws.recv(), timeout=30.0)
                data = json.loads(resp)
                print(f"Received: type={data['type']}")
                if data["type"] == "error":
                    print(f"ERROR: {data.get('content', '')}")
                    break
                elif data["type"] == "response":
                    print(f"FINAL: {data.get('content', '')}")
                    break
            except Exception as e:
                print(f"Timeout/Exception: {e}")
                break

asyncio.run(test_flow())
