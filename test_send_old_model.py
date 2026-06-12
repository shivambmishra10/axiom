import asyncio
import websockets
import json

async def send_old_model():
    uri = "ws://localhost:8080/ws"
    async with websockets.connect(uri) as ws:
        print('Connected to server, sending old model...')
        await ws.send(json.dumps({
            "type": "message",
            "model": "claude-sonnet-4-6",
            "content": "Hello from test"
        }))

        while True:
            msg = await ws.recv()
            print('RECV:', msg)
            # exit after receiving an error or response
            data = json.loads(msg)
            if data.get('type') in ('error', 'response'):
                break

asyncio.run(send_old_model())
