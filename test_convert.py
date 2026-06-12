import json
from google import genai
from google.genai import types

anthropic_tools = [
    {
        "name": "find_file",
        "description": "Find files on the filesystem",
        "input_schema": {
            "type": "object",
            "properties": {
                "search_path": {"type": "string", "description": "dir"},
                "filename": {"type": "string", "description": "name"},
            },
            "required": ["search_path", "filename"],
        },
    }
]

gemini_tools = []
for t in anthropic_tools:
    props = {}
    for k, v in t["input_schema"]["properties"].items():
        props[k] = {
            "type": v["type"].upper(),
            "description": v.get("description", "")
        }
    
    gemini_tools.append({
        "name": t["name"],
        "description": t["description"],
        "parameters": {
            "type": "OBJECT",
            "properties": props,
            "required": t["input_schema"].get("required", [])
        }
    })

print(json.dumps(gemini_tools, indent=2))

import os
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
response = client.models.generate_content(
    model='gemini-3.5-flash',
    contents='find a file called test.py in ~',
    config=types.GenerateContentConfig(
        tools=[{"function_declarations": gemini_tools}]
    )
)
print(response.function_calls)
