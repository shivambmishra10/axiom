"""
AXIOM — Autonomous AI Assistant
FastAPI backend with WebSocket for real-time agent communication.
"""

import asyncio
import json
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from agent import AxiomAgent

load_dotenv()
WORKSPACE_PATH = os.environ.get("WORKSPACE_PATH", os.path.expanduser("~/Desktop/axiom-workspace"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ensure workspace directory exists on startup."""
    os.makedirs(WORKSPACE_PATH, exist_ok=True)
    print(f"\n{'='*50}")
    print(f"  AXIOM is running")
    print(f"  UI:        http://localhost:8080")
    print(f"  Workspace: {WORKSPACE_PATH}")
    print(f"{'='*50}\n")
    yield


app = FastAPI(title="AXIOM", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files (CSS, JS, images)
static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
async def root():
    """Serve the main chat UI."""
    return FileResponse(os.path.join(static_dir, "index.html"))


@app.get("/health")
async def health():
    return {"status": "ok", "workspace": WORKSPACE_PATH}


@app.get("/download")
async def download_file(path: str):
    """Serve a file for download based on absolute path."""
    import os
    if not os.path.exists(path) or not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="File not found")
    
    filename = os.path.basename(path)
    return FileResponse(path, filename=filename)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time agent communication."""
    await websocket.accept()

    agent = AxiomAgent(websocket, workspace_path=WORKSPACE_PATH)

    # Send welcome message
    await websocket.send_json({
        "type": "system",
        "content": (
            "Connected to AXIOM. I can operate on your local machine — "
            "find files, run commands, modify code, and more. "
            f"Workspace: `{WORKSPACE_PATH}`"
        ),
    })

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "content": "Invalid message format.",
                })
                continue

            msg_type = data.get("type", "message")

            if msg_type == "message":
                content = data.get("content", "").strip()
                model = data.get("model", "gemini-3.5-flash")
                if not content:
                    continue
                await agent.handle_message(content, model)

            elif msg_type == "cancel":
                await websocket.send_json({
                    "type": "system",
                    "content": "Operation cancelled.",
                })

            elif msg_type == "ping":
                await websocket.send_json({"type": "pong"})

    except WebSocketDisconnect:
        print("Client disconnected")
    except Exception as e:
        print(f"WebSocket error: {e}")
        try:
            await websocket.send_json({
                "type": "error",
                "content": f"Server error: {str(e)}",
            })
        except Exception:
            pass


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=False)
