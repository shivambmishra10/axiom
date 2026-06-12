import os
import anthropic
from dotenv import load_dotenv

load_dotenv()

# Models to test - covering various Sonnet versions
models_to_test = [
    "claude-sonnet-4-20250514",      # Old name
    "claude-3-5-sonnet-20241022",    # Older version
    "claude-sonnet-4.1-20250514",    # Potential newer name
    "claude-sonnet-4.2-20250514",    # Another potential newer name
    "claude-sonnet-latest",          # Latest alias
    "claude-sonnet-4-latest",        # Sonnet 4 latest
]

api_key = os.environ.get("ANTHROPIC_API_KEY")
if not api_key:
    print("ERROR: ANTHROPIC_API_KEY not found in .env")
    exit(1)

print(f"API Key found: {api_key[:20]}...\n")

client = anthropic.Anthropic(api_key=api_key)

for model in models_to_test:
    try:
        print(f"Testing: {model}...", end=" ")
        resp = client.messages.create(
            model=model,
            max_tokens=1,
            messages=[{"role": "user", "content": "test"}]
        )
        print(f"✅ SUCCESS")
    except Exception as e:
        error_msg = str(e)
        if "not_found" in error_msg or "404" in error_msg:
            print(f"❌ NOT FOUND (404)")
        elif "invalid_request_error" in error_msg:
            print(f"❌ INVALID REQUEST")
        else:
            print(f"❌ ERROR: {error_msg[:60]}")
