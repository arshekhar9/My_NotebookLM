import uuid
from dataclasses import dataclass
from typing import Optional


@dataclass
class Message:
    role: str
    content: str


class SessionManager:
    def __init__(self, max_history: int = 4):
        self.max_history = max_history
        self.sessions: dict = {}

    def create_session(self) -> str:
        session_id = f"session_{str(uuid.uuid4())[:8]}"
        self.sessions[session_id] = []
        return session_id

    def add_message(self, session_id: str, role: str, content: str):
        if session_id not in self.sessions:
            self.sessions[session_id] = []
        self.sessions[session_id].append(Message(role=role, content=content))
        max_messages = self.max_history * 2
        if len(self.sessions[session_id]) > max_messages:
            self.sessions[session_id] = self.sessions[session_id][-max_messages:]

    def add_exchange(self, session_id: str, user_msg: str, assistant_msg: str):
        self.add_message(session_id, "user", user_msg)
        self.add_message(session_id, "assistant", assistant_msg)

    def get_conversation_history(self, session_id: Optional[str]) -> Optional[str]:
        if not session_id or session_id not in self.sessions:
            return None
        messages = self.sessions[session_id]
        if not messages:
            return None
        return "\n".join(f"{m.role.capitalize()}: {m.content}" for m in messages)

    def clear_session(self, session_id: str):
        if session_id in self.sessions:
            self.sessions[session_id] = []

    def clear_all_sessions(self):
        self.sessions = {}
