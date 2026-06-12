import json
import asyncio
import os

class MCPClient:
    def __init__(self):
        self.servers = {}
    
    async def start_server(self, name, command):
        process = await asyncio.create_subprocess_exec(
            *command,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        self.servers[name] = process
        
        # Read the initialization messages (MCP protocol requires init)
        init_req = {
            "jsonrpc": "2.0",
            "id": 0,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "axiom", "version": "1.0.0"}
            }
        }
        process.stdin.write(json.dumps(init_req).encode() + b'\n')
        await process.stdin.drain()
        # Read init response
        await process.stdout.readline()
        
        # Send initialized notification
        init_notif = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized"
        }
        process.stdin.write(json.dumps(init_notif).encode() + b'\n')
        await process.stdin.drain()
        
        return process
    
    async def call_tool(self, server_name, tool_name, params):
        if server_name not in self.servers:
            raise Exception(f"Server {server_name} not started")
            
        request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": params
            }
        }
        server = self.servers[server_name]
        server.stdin.write(json.dumps(request).encode() + b'\n')
        await server.stdin.drain()
        
        response_line = await server.stdout.readline()
        if not response_line:
            err = await server.stderr.read()
            raise Exception(f"MCP server crashed or disconnected. Stderr: {err.decode()}")
            
        response = json.loads(response_line)
        if "error" in response:
            raise Exception(response["error"].get("message", "Unknown error"))
            
        return response.get("result", {})
