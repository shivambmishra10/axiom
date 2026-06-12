import json
import os
from google import genai
from google.genai import types

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

gemini_tools = [
    {
        "name": "read_file",
        "description": "Read file contents",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "file_path": {"type": "STRING", "description": "path"}
            },
            "required": ["file_path"]
        }
    }
]

conversation = [
    types.Content(role="user", parts=[types.Part.from_text(text="Read test.py please")])
]

response = client.models.generate_content(
    model='gemini-3.5-flash',
    contents=conversation,
    config=types.GenerateContentConfig(
        tools=[{"function_declarations": gemini_tools}]
    )
)

print("Assistant parts:", response.candidates[0].content.parts)
conversation.append(response.candidates[0].content)

if response.function_calls:
    fc = response.function_calls[0]
    print(f"Calling {fc.name} with {fc.args}")
    
    # Add function response
    conversation.append(
        types.Content(
            role="user",
            parts=[types.Part.from_function_response(
                name=fc.name,
                response={"content": "print('hello world')"}
            )]
        )
    )
    
    response2 = client.models.generate_content(
        model='gemini-3.5-flash',
        contents=conversation,
        config=types.GenerateContentConfig(
            tools=[{"function_declarations": gemini_tools}]
        )
    )
    
    print("Final response:", response2.text)
