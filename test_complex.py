import asyncio
from agent import AxiomAgent

class MockWebSocket:
    async def send_json(self, data):
        print("WS SENT TYPE:", data.get("type"))
        if data.get("type") == "tool_call":
            print("  Tool:", data.get("tool"))
        elif data.get("type") == "error":
            print("  Error:", data.get("content"))
        elif data.get("type") == "response":
            print("  Response:", data.get("content")[:100] + "...")

async def test():
    ws = MockWebSocket()
    agent = AxiomAgent(ws)
    prompt = "Analyze the trade_data.csv file in the workspace to find all trades where Notional is over 10000000. Create a new CSV file on my Desktop called 'high_value_trades.csv' with just those trades. Then, write a python script on my Desktop called 'process_trades.py' that reads 'high_value_trades.csv' and prints a formatted summary. Finally, run the python script and show me the output!"
    await agent.handle_message(prompt)

asyncio.run(test())
