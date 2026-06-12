import asyncio
import websockets
import json

async def test():
    uri = "ws://localhost:8080/ws"
    async with websockets.connect(uri) as websocket:
        msg = "Analyze the trade_data.csv file in the workspace to find all trades where Notional is over 10000000. Create a new CSV file on my Desktop called 'high_value_trades.csv' with just those trades. Then, write a python script on my Desktop called 'process_trades.py' that reads 'high_value_trades.csv' and prints a formatted summary. Finally, run the python script and show me the output!"
        await websocket.send(msg)
        
        while True:
            try:
                response = await websocket.recv()
                data = json.loads(response)
                print(f"Received type: {data.get('type')}")
                if data.get("type") in ["error", "response"]:
                    print(f"Content: {data.get('content')}")
                    break
            except websockets.exceptions.ConnectionClosed:
                print("Connection closed")
                break

asyncio.run(test())
