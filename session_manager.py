from fastapi import WebSocket
import json
from models import SharedState, Asset

class SessionManager:
    def __init__(self):
        # Maps session_id to a list of active WebSocket connections
        self.sessions: dict[str, list[WebSocket]] = {}
        # Maps session_id to the current SharedState
        self.shared_states: dict[str, SharedState] = {}

    async def connect(self, websocket: WebSocket, session_id: str):
        await websocket.accept()
        
        if session_id not in self.sessions:
            self.sessions[session_id] = []
            self.shared_states[session_id] = SharedState()
        
        self.sessions[session_id].append(websocket)
        
        # Hydrate the client with the initial state upon connection
        initial_state = self.shared_states[session_id].model_dump_json()
        await websocket.send_text(initial_state)

    def disconnect(self, websocket: WebSocket, session_id: str):
        if session_id in self.sessions:
            self.sessions[session_id].remove(websocket)
            # Clean up empty sessions to free memory
            if not self.sessions[session_id]:
                del self.sessions[session_id]
                del self.shared_states[session_id]

    async def broadcast_state_update(self, session_id: str, new_state_data: dict):
        if session_id in self.shared_states:
            # Update the master state model with incoming data
            current_state = self.shared_states[session_id]
            updated_state = current_state.model_copy(update=new_state_data)
            self.shared_states[session_id] = updated_state
            
            await self._broadcast_current_state(session_id)

    async def add_asset(self, session_id: str, asset_data: dict):
        if session_id in self.shared_states:
            try:
                # Validate the incoming dictionary against our Pydantic Asset model
                new_asset = Asset(**asset_data)
                self.shared_states[session_id].assets.append(new_asset)
                await self._broadcast_current_state(session_id)
            except Exception as e:
                print(f"Error adding asset: {e}")

    async def remove_asset(self, session_id: str, asset_id: str):
        if session_id in self.shared_states:
            state = self.shared_states[session_id]
            # Filter out the asset with the matching ID
            state.assets = [a for a in state.assets if a.id != asset_id]
            await self._broadcast_current_state(session_id)
            
    async def _broadcast_current_state(self, session_id: str):
        """Helper method to broadcast the current state to all clients in a session."""
        if session_id in self.shared_states:
            state_json = self.shared_states[session_id].model_dump_json()
            for connection in self.sessions.get(session_id, []):
                await connection.send_text(state_json)

    async def broadcast_event(self, session_id: str, event_data: dict):
        # Broadcast transient events (like "shaktipat") that don't need persistent saving
        event_json = json.dumps(event_data)
        for connection in self.sessions.get(session_id, []):
            await connection.send_text(event_json)

# Create a global instance to be imported by the main router
manager = SessionManager()