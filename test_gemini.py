import os
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

tools = [
    {
        "function_declarations": [
            {
                "name": "find_file",
                "description": "Find files",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "filename": {"type": "STRING"}
                    },
                    "required": ["filename"]
                }
            }
        ]
    }
]

response = client.models.generate_content(
    model='gemini-2.5-flash',
    contents='find a file called test.py',
    config=types.GenerateContentConfig(
        tools=tools
    )
)
print("Function calls:", response.function_calls)
