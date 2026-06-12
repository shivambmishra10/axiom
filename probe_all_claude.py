import os
import anthropic
from dotenv import load_dotenv

load_dotenv()

# Broader set of Claude models to test
models_to_test = [
    "claude-4-20250514",            # Claude 4
    "claude-4-latest",              # Claude 4 latest
    "claude-4-turbo-20250514",      # Claude 4 turbo
    "claude-opus-4-latest",         # Opus
    "claude-opus-20250729",         # Opus with version
    "claude-3-opus-20250219",       # Claude 3 Opus
    "claude-3-haiku-20250307",      # Claude 3 Haiku
]

api_key = os.environ.get("ANTHROPIC_API_KEY")
client = anthropic.Anthropic(api_key=api_key)

for model in models_to_test:
    try:
        print(f"Testing: {model:40} ", end="")
        resp = client.messages.create(
            model=model,
            max_tokens=1,
            messages=[{"role": "user", "content": "test"}]
        )
        print(f"✅ WORKS!")
    except Exception as e:
        error_msg = str(e)
        if "not_found" in error_msg or "404" in error_msg:
            print(f"❌ 404")
        elif "invalid_request_error" in error_msg:
            print(f"❌ INVALID")
        else:
            print(f"❌ {error_msg[:40]}")
