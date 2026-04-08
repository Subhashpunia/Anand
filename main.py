from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import json
from session_manager import manager

app = FastAPI(title="Ananda Divine Mirror Signaling Server")

# Configure CORS so the React frontend can communicate with the backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Note: Restrict this to your frontend domain in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Ananda Divine Mirror server is running. Awaiting WebSocket connections."}

@app.websocket("/ws/session/{session_id}")
async def session_endpoint(websocket: WebSocket, session_id: str):
    await manager.connect(websocket, session_id)
    try:
        while True:
            # Wait for messages from the Admin or Client
            data = await websocket.receive_text()
            payload = json.loads(data)
            
            # Differentiate between persistent state updates and trigger events
            if "action" in payload:
                action = payload["action"]
                if action == "add_asset":
                    await manager.add_asset(session_id, payload.get("asset", {}))
                elif action == "remove_asset":
                    await manager.remove_asset(session_id, payload.get("asset_id"))
            elif "trigger_animation" in payload:
                # Handle one-off animations like Shaktipat or Tool Cuts
                await manager.broadcast_event(session_id, payload)
            else:
                # Handle continuous state changes (dragging items, changing environment)
                await manager.broadcast_state_update(session_id, payload)
                
    except WebSocketDisconnect:
        manager.disconnect(websocket, session_id)
    except Exception as e:
        print(f"Error in WebSocket stream: {e}")
        manager.disconnect(websocket, session_id)

if __name__ == "__main__":
    import uvicorn
    # This block allows you to run the file directly via `python main.py`
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)