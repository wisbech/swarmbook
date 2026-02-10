"""SwarmBook - the shared message board"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import json

from swarm.types import Message, MessageType


@dataclass
class SwarmBook:
    """Shared message board where all agents communicate"""
    
    messages: list[Message] = field(default_factory=list)
    archived_messages: list[Message] = field(default_factory=list)
    
    def post(self, agent_id: str, agent_name: str, message_type: MessageType, 
             content: str, **kwargs) -> Message:
        """Post a message to the board"""
        import uuid
        from datetime import datetime
        
        msg = Message(
            id=f"msg-{uuid.uuid4().hex[:8]}",
            timestamp=datetime.utcnow(),
            agent_id=agent_id,
            agent_name=agent_name,
            message_type=message_type,
            content=content,
            **kwargs
        )
        self.messages.append(msg)
        return msg
    
    def archive_successful(self, message_id: str) -> bool:
        """Move a successful message to permanent storage"""
        for i, msg in enumerate(self.messages):
            if msg.id == message_id:
                msg.persisted = True
                msg.status = "archived"
                self.archived_messages.append(msg)
                self.messages.pop(i)
                return True
        return False
    
    def get_message(self, message_id: str) -> Optional[Message]:
        """Retrieve a message by ID"""
        for msg in self.messages + self.archived_messages:
            if msg.id == message_id:
                return msg
        return None
    
    def get_messages_by_type(self, message_type: MessageType) -> list[Message]:
        """Get all messages of a specific type"""
        return [m for m in self.messages if m.message_type == message_type]
    
    def get_agent_messages(self, agent_id: str) -> list[Message]:
        """Get all messages from a specific agent"""
        return [m for m in self.messages if m.agent_id == agent_id]
    
    def add_vote(self, message_id: str, agent_id: str, vote_type: str) -> bool:
        """Add a vote to a message"""
        msg = self.get_message(message_id)
        if msg:
            msg.votes[agent_id] = vote_type
            return True
        return False
    
    def get_vote_count(self, message_id: str) -> dict:
        """Get vote tallies for a message"""
        msg = self.get_message(message_id)
        if not msg:
            return {}
        
        counts = {"approve": 0, "reject": 0, "abstain": 0}
        for vote in msg.votes.values():
            if vote in counts:
                counts[vote] += 1
        return counts
    
    def export_json(self) -> str:
        """Export messages for persistence"""
        data = {
            "messages": [self._msg_to_dict(m) for m in self.messages],
            "archived": [self._msg_to_dict(m) for m in self.archived_messages],
            "export_timestamp": datetime.utcnow().isoformat()
        }
        return json.dumps(data, indent=2)
    
    @staticmethod
    def _msg_to_dict(msg: Message) -> dict:
        """Convert message to dict for JSON serialization"""
        return {
            "id": msg.id,
            "timestamp": msg.timestamp.isoformat(),
            "agent_id": msg.agent_id,
            "agent_name": msg.agent_name,
            "message_type": msg.message_type.value,
            "content": msg.content,
            "votes": msg.votes,
            "status": msg.status,
            "credit_earned": msg.credit_earned,
            "persisted": msg.persisted,
        }
    
    def __len__(self) -> int:
        """Total messages (active + archived)"""
        return len(self.messages) + len(self.archived_messages)
    
    def summary(self) -> str:
        """Human-readable summary of board state"""
        return f"""
SwarmBook Status:
  Active messages: {len(self.messages)}
  Archived messages: {len(self.archived_messages)}
  Total messages: {len(self)}
  
Message types:
""" + "\n".join([
    f"  - {mt.value}: {sum(1 for m in self.messages if m.message_type == mt)}"
    for mt in MessageType
]) + f"""

Pending votes: {sum(1 for m in self.messages if m.status == 'pending')}
"""
