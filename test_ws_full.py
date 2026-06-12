import asyncio
import websockets
import json

async def test_flow():
    uri = "ws://localhost:8080/ws"
    async with websockets.connect(uri) as ws:
        await ws.send(json.dumps({
            "type": "message",
            "model": "claude-sonnet-4-6",
            "content": "Can you grab all https://github.com/shivambmishra10/settlement_type prs there in this?"
        }))
        
        while True:
            try:
                resp = await asyncio.wait_for(ws.recv(), timeout=60.0)
                data = json.loads(resp)
                print(f"Received: type={data['type']}")
                if data["type"] == "response":
                    print(f"FINAL TEXT: {data.get('content', '')}")
                    break
                elif data["type"] == "error":
                    print(f"ERROR: {data.get('content', '')}")
                    break
                elif data["type"] == "stream":
                    print(f"STREAM: {data.get('content', '')}")
                elif data["type"] == "tool_call":
                    print(f"TOOL CALL: {data.get('tool')}")
                elif data["type"] == "tool_result":
                    print(f"TOOL RESULT for {data.get('tool')}")
                elif data["type"] == "terminal":
                    print(f"TERMINAL: {data.get('content')}")
            except Exception as e:
                print(f"Timeout or exception: {e}")
                break

asyncio.run(test_flow())
