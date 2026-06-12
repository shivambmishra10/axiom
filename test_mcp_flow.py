import asyncio
import websockets
import json

async def test_flow():
    uri = "ws://localhost:8080/ws"
    async with websockets.connect(uri) as ws:
        # Step 1: Send the instruction
        print("Sending instruction...")
        await ws.send(json.dumps({
            "type": "message",
            "model": "claude-3-5-sonnet-20241022",
            "content": "add a new enum value TEST_FULL_FLOW to settlement.py"
        }))
        
        # Step 2: Listen for agent asking for approval
        while True:
            resp = await ws.recv()
            data = json.loads(resp)
            if data["type"] == "stream":
                print(data["content"], end="", flush=True)
            elif data["type"] == "response":
                print("\n\nAgent Response finished.")
                if "yes raise PR" in data["content"]:
                    break
            elif data["type"] == "terminal":
                print(f"[Terminal] {data['content']}")
                
        # Step 3: Approve
        print("\nApproving PR...")
        await ws.send(json.dumps({
            "type": "message",
            "model": "claude-sonnet-4-6",
        }))
        
        # Step 4: Wait for PR URL
        while True:
            resp = await ws.recv()
            data = json.loads(resp)
            if data["type"] == "stream":
                print(data["content"], end="", flush=True)
            elif data["type"] == "response":
                print("\n\nFlow complete.")
                break
            elif data["type"] == "terminal":
                print(f"[Terminal] {data['content']}")

asyncio.run(test_flow())
