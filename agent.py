import json
import os
import csv
import difflib
import asyncio
from dotenv import load_dotenv

load_dotenv()

import anthropic
import sys
try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None

from sandbox import execute
from mcp_client import MCPClient

SYSTEM_PROMPT = """You are AXIOM, an autonomous AI assistant that operates directly on the user's local computer.
You have access to REAL tools that interact with the ACTUAL filesystem and terminal, including MCP (Model Context Protocol) servers for Git and GitHub.

The user's home directory is: {home_dir}
The user's Desktop is: {home_dir}/Desktop
Workspace: {workspace_path}

## PR Flow Instructions
You are STRICTLY FORBIDDEN from creating branches, committing changes, pushing code, or raising PRs without explicit user approval. 

When the user asks you to modify a file and raise a PR, you MUST follow this strict flow:
1. Modify the file using `write_file`.
2. Generate a diff using `git_diff`. 
3. STOP executing tools and ask the user: "Here are the changes. Do you want me to raise a PR? Reply 'yes raise PR' to proceed or 'no revert' to undo."
4. DO NOT proceed to step 5 until the user has replied.

5. ONLY IF the user replies exactly "yes raise PR":
   - Use `create_branch` to make a branch (e.g. axiom/feature)
   - Use `commit_changes` with a descriptive message
   - Use `push_branch` to push it
   - Use `create_pull_request` to raise the PR. Give the URL to the user.
6. ONLY IF the user replies "no revert":
   - Use `revert_changes`

Important: You MUST wait for approval BEFORE branching, committing, or pushing!

## Standard Guidelines
- Use read_file to see current contents before modifying
- If you create or modify a file, offer a download link like: [Download filename](/download?path=/path/to/file)
"""

TOOLS = [
    {
        "name": "find_file",
        "description": "Find files",
        "input_schema": {"type": "object", "properties": {"search_path": {"type": "string"}, "filename": {"type": "string"}}, "required": ["search_path", "filename"]},
    },
    {
        "name": "read_file",
        "description": "Read file contents",
        "input_schema": {"type": "object", "properties": {"file_path": {"type": "string"}}, "required": ["file_path"]},
    },
    {
        "name": "write_file",
        "description": "Write or modify file contents",
        "input_schema": {"type": "object", "properties": {"file_path": {"type": "string"}, "content": {"type": "string"}}, "required": ["file_path", "content"]},
    },
    {
        "name": "run_command",
        "description": "Run shell command",
        "input_schema": {"type": "object", "properties": {"command": {"type": "string"}, "working_directory": {"type": "string"}}, "required": ["command"]},
    },
    {
        "name": "analyze_csv",
        "description": "Analyze CSV",
        "input_schema": {"type": "object", "properties": {"file_path": {"type": "string"}}, "required": ["file_path"]},
    },
    {
        "name": "git_diff",
        "description": "Get git diff of current workspace",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "create_branch",
        "description": "Create a new git branch",
        "input_schema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]},
    },
    {
        "name": "commit_changes",
        "description": "Stage and commit changes",
        "input_schema": {"type": "object", "properties": {"message": {"type": "string"}}, "required": ["message"]},
    },
    {
        "name": "push_branch",
        "description": "Push branch to origin",
        "input_schema": {"type": "object", "properties": {"branch": {"type": "string"}}, "required": ["branch"]},
    },
    {
        "name": "create_pull_request",
        "description": "Create a GitHub pull request",
        "input_schema": {"type": "object", "properties": {"title": {"type": "string"}, "body": {"type": "string"}, "head": {"type": "string"}}, "required": ["title", "body", "head"]},
    },
    {
        "name": "list_pull_requests",
        "description": "List all pull requests for the repository",
        "input_schema": {"type": "object", "properties": {"state": {"type": "string", "description": "State of PRs to list: open, closed, or all"}}},
    },
    {
        "name": "github_api_request",
        "description": "Make a direct, generic REST API request to GitHub. Allows fetching issues, commenting on PRs, fetching repository details, etc.",
        "input_schema": {
            "type": "object", 
            "properties": {
                "endpoint": {"type": "string", "description": "The GitHub API endpoint (e.g., 'repos/owner/repo/issues')"}, 
                "method": {"type": "string", "description": "HTTP method (GET, POST, PATCH)"}, 
                "body": {"type": "object", "description": "JSON body for POST/PATCH"}
            }, 
            "required": ["endpoint"]
        },
    },
    {
        "name": "revert_changes",
        "description": "Revert uncommitted changes in the workspace",
        "input_schema": {"type": "object", "properties": {}},
    }
]

def _anthropic_tools_to_gemini():
    if not genai: return []
    decls = []
    for tool in TOOLS:
        schema = tool["input_schema"]
        properties = {}
        for prop_name, prop_data in schema.get("properties", {}).items():
            properties[prop_name] = types.Schema(
                type=types.Type.STRING,
                description=prop_data.get("description", "")
            )
            
        decl = types.FunctionDeclaration(
            name=tool["name"],
            description=tool["description"],
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties=properties,
                required=schema.get("required", [])
            )
        )
        decls.append(decl)
    return [types.Tool(function_declarations=decls)]

class AxiomAgent:
    def __init__(self, websocket, workspace_path: str | None = None):
        self.websocket = websocket
        self.workspace_path = workspace_path or os.environ.get("WORKSPACE_PATH", os.path.expanduser("~/Desktop/axiom-workspace"))
        self.home_dir = os.path.expanduser("~")
        
        self.anthropic_client = None
        self.gemini_client = None

        self.generic_conversation = []
        self.system_prompt = SYSTEM_PROMPT.format(
            workspace_path=self.workspace_path,
            home_dir=self.home_dir,
        )
        
        self.mcp = MCPClient()
        self.mcp_started = False

    async def send(self, msg_type: str, **kwargs):
        await self.websocket.send_json({"type": msg_type, **kwargs})

    async def _init_mcp(self):
        if not self.mcp_started:
            python_exec = os.environ.get("PYTHON_EXECUTABLE") or sys.executable or "python3"
            await self.mcp.start_server("git_github", [python_exec, "mcp_git_server.py", self.workspace_path])
            self.mcp_started = True

    async def handle_message(self, content: str, model: str = "gemini-3.5-flash"):
        await self._init_mcp()
        self.generic_conversation.append({"role": "user", "text": content})
        await self.send("thinking", content=f"Analyzing your request using {model}...")

        # Map deprecated/removed model names to available equivalents
        model_map = {
            "claude-sonnet-4-20250514": "claude-sonnet-4-6",
            "claude-3-5-sonnet-20241022": "claude-sonnet-4-6",
        }
        model = model_map.get(model, model)

        try:
            if model.startswith("claude"):
                await self._handle_anthropic(model)
            elif model.startswith("gemini"):
                await self._handle_gemini(model)
            else:
                await self.send("error", content=f"❌ Unsupported model: {model}")
        except Exception as e:
            await self.send("error", content=f"❌ Error: {str(e)}")

    async def _handle_anthropic(self, model: str):
        if not self.anthropic_client:
            self.anthropic_client = anthropic.Anthropic()
            
        messages = []
        for msg in self.generic_conversation:
            messages.append({"role": msg["role"], "content": msg["text"]})
                
        response = self.anthropic_client.messages.create(
            model=model,
            system=self.system_prompt,
            messages=messages,
            tools=TOOLS,
            max_tokens=4096,
        )
        
        iteration = 0
        while response.stop_reason == "tool_use" and iteration < 15:
            iteration += 1
            
            assistant_content = []
            for block in response.content:
                if hasattr(block, "model_dump"):
                    assistant_content.append(block.model_dump())
                else:
                    assistant_content.append({"type": "text", "text": str(block)})
            messages.append({"role": "assistant", "content": assistant_content})
            
            tool_results = []
            for block in response.content:
                if block.type == "text" and block.text.strip():
                    await self.send("stream", content=block.text)
                elif block.type == "tool_use":
                    await self.send("tool_call", tool=block.name, args=block.input, id=block.id)
                    result = await self.execute_tool(block.name, block.input)
                    await self.send("tool_result", tool=block.name, output=result, id=block.id, status=result.get("status", "unknown"))
                    
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result, default=str),
                    })
            
            if not tool_results:
                break
                
            messages.append({"role": "user", "content": tool_results})
            await self.send("thinking", content="Analyzing results...")
            
            response = self.anthropic_client.messages.create(
                model=model,
                system=self.system_prompt,
                messages=messages,
                tools=TOOLS,
                max_tokens=4096,
            )
            
        final_text = ""
        for block in response.content:
            if block.type == "text":
                final_text += block.text
                
        self.generic_conversation.append({"role": "assistant", "text": final_text})
        await self.send("response", content=final_text)

    async def _handle_gemini(self, model: str):
        if not genai:
            raise Exception("google-genai SDK is not installed.")
        if not self.gemini_client:
            self.gemini_client = genai.Client()
            
        contents = []
        for msg in self.generic_conversation:
            role = "user" if msg["role"] == "user" else "model"
            contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["text"])]))
            
        config = types.GenerateContentConfig(
            system_instruction=self.system_prompt,
            tools=_anthropic_tools_to_gemini(),
            temperature=0,
        )
        
        response = self.gemini_client.models.generate_content(
            model=model,
            contents=contents,
            config=config,
        )
        
        iteration = 0
        while response.function_calls and iteration < 15:
            iteration += 1
            contents.append(response.candidates[0].content)
            
            part_responses = []
            for call in response.function_calls:
                await self.send("tool_call", tool=call.name, args=call.args, id=call.name)
                result = await self.execute_tool(call.name, call.args)
                await self.send("tool_result", tool=call.name, output=result, id=call.name, status=result.get("status", "unknown"))
                part_responses.append(types.Part.from_function_response(name=call.name, response=result))
                
            contents.append(types.Content(role="user", parts=part_responses))
            await self.send("thinking", content="Analyzing results...")
            response = self.gemini_client.models.generate_content(
                model=model,
                contents=contents,
                config=config,
            )
            
        final_text = response.text or ""
        self.generic_conversation.append({"role": "assistant", "text": final_text})
        await self.send("response", content=final_text)

    async def execute_tool(self, name: str, args: dict) -> dict:
        clean_args = {}
        for k, v in args.items():
            if isinstance(v, dict):
                clean_args[k] = json.dumps(v)
            else:
                clean_args[k] = str(v)
                
        # Send streaming terminal updates for MCP calls
        mcp_tools = ["git_diff", "create_branch", "commit_changes", "push_branch", "create_pull_request", "revert_changes", "list_pull_requests", "github_api_request"]
        if name in mcp_tools:
            await self.send("terminal", content=f"🔌 Calling MCP server: {name}", status="running")
            try:
                res = await self.mcp.call_tool("git_github", name, clean_args)
                await self.send("terminal", content=f"✅ {name} completed", status="success")
                return {"status": "success", "result": res}
            except Exception as e:
                await self.send("terminal", content=f"❌ {name} failed: {e}", status="error")
                return {"status": "error", "error": str(e)}

        handlers = {
            "find_file": self._find_file,
            "read_file": self._read_file,
            "write_file": self._write_file,
            "run_command": self._run_command,
            "analyze_csv": self._analyze_csv,
        }
        
        handler = handlers.get(name)
        if not handler:
            return {"status": "error", "error": f"Unknown tool: {name}"}
        try:
            return handler(clean_args)
        except Exception as e:
            return {"status": "error", "error": str(e)}

    def _find_file(self, args: dict) -> dict:
        search_path = os.path.expanduser(args.get("search_path", self.home_dir))
        filename = args.get("filename", "")
        cmd = f'find "{search_path}" -name "{filename}" -type f 2>/dev/null'
        result = execute(cmd)
        if result["status"] == "success" and result.get("stdout", "").strip():
            files = [f for f in result["stdout"].strip().split("\n") if f]
            return {"status": "success", "found_files": files, "count": len(files)}
        return {"status": "success", "found_files": [], "count": 0}

    def _read_file(self, args: dict) -> dict:
        path = os.path.expanduser(args.get("file_path", ""))
        try:
            with open(path, "r") as f:
                content = f.read()
            return {"status": "success", "content": content}
        except Exception as e:
            return {"status": "error", "error": str(e)}

    def _write_file(self, args: dict) -> dict:
        path = os.path.expanduser(args.get("file_path", ""))
        new_content = args.get("content", "")
        try:
            with open(path, "w") as f:
                f.write(new_content)
            return {"status": "success"}
        except Exception as e:
            return {"status": "error", "error": str(e)}

    def _run_command(self, args: dict) -> dict:
        command = args.get("command", "")
        cwd = os.path.expanduser(args.get("working_directory", self.workspace_path))
        return execute(command, cwd=cwd)

    def _analyze_csv(self, args: dict) -> dict:
        path = os.path.expanduser(args.get("file_path", ""))
        try:
            with open(path, "r") as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            return {"status": "success", "row_count": len(rows), "sample": rows[:3]}
        except Exception as e:
            return {"status": "error", "error": str(e)}
