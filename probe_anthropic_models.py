import os
import anthropic

models_to_test = [
    "claude-sonnet-4-20250514",
    "claude-3-5-sonnet-20241022",
    "claude-4",
    "claude-instant-v1",
]

api_key = os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_API") or os.environ.get("ANTHROPIC_API_KEY_OLD")
if not api_key:
    print('No Anthropic API key found in environment variables (ANTHROPIC_API_KEY).')
    # The anthropic library will try env var names; attempt client without key

client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()

for model in models_to_test:
    try:
        print(f"Testing model: {model}")
        resp = client.messages.create(
            model=model,
            max_tokens=1,
            messages=[{"role": "user", "content": "ping"}]
        )
        print(f"  Success for {model}: Response length {len(resp.content)}")
    except Exception as e:
        print(f"  Error for {model}: {e}")
