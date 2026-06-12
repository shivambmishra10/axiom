import asyncio
from agent import AxiomAgent

class MockWebSocket:
    async def send_json(self, data):
        print("WS SENT:", data)

async def test():
    ws = MockWebSocket()
    agent = AxiomAgent(ws)
    await agent.handle_message("list the files in ~")

asyncio.run(test())
