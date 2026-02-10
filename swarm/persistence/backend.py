"""Persistence Layer - SOLID Interface"""

from abc import ABC, abstractmethod
from typing import Any, Optional
from datetime import datetime
import json


class PersistenceBackend(ABC):
    """
    Abstract persistence backend - SOLID Dependency Inversion
    
    Any storage implementation (memU, SQLite, Redis) can replace another
    without changing swarm code.
    """
    
    @abstractmethod
    async def save(self, key: str, value: Any, metadata: dict = None) -> None:
        """
        Save state with optional metadata
        
        Args:
            key: Unique identifier (e.g., "agent:pioneer-001:state")
            value: Data to persist
            metadata: Optional {timestamp, tags, version, etc}
        """
        pass
    
    @abstractmethod
    async def load(self, key: str) -> Optional[Any]:
        """Load persisted state"""
        pass
    
    @abstractmethod
    async def exists(self, key: str) -> bool:
        """Check if key exists"""
        pass
    
    @abstractmethod
    async def delete(self, key: str) -> None:
        """Delete persisted state"""
        pass
    
    @abstractmethod
    async def query(self, pattern: str) -> list[tuple[str, Any]]:
        """
        Query by pattern (e.g., "agent:*:credit" matches all agent credits)
        
        Returns: List of (key, value) tuples
        """
        pass
    
    @abstractmethod
    async def list_keys(self, prefix: str = "") -> list[str]:
        """List all keys with given prefix"""
        pass
    
    @abstractmethod
    async def transaction(self, operations: list[tuple[str, str, Any]]) -> bool:
        """
        Atomic multi-operation transaction
        
        Args:
            operations: List of (key, operation, value)
                       operation: "save", "delete", "increment"
        """
        pass
    
    @abstractmethod
    async def audit_log(self, action: str, key: str, change: str, 
                       actor: str) -> None:
        """Log all changes for audit trail"""
        pass
    
    @abstractmethod
    async def get_audit_trail(self, key: str) -> list[dict]:
        """Retrieve audit trail for a key"""
        pass


class MemoryStore:
    """
    High-level memory API on top of persistence backend
    
    Provides domain-specific operations without exposing backend details
    """
    
    def __init__(self, backend: PersistenceBackend):
        self.backend = backend
    
    async def save_agent_state(self, agent_id: str, state: dict) -> None:
        """Save agent state (traits, credit, history)"""
        await self.backend.save(
            key=f"agent:{agent_id}:state",
            value=state,
            metadata={
                "timestamp": datetime.utcnow().isoformat(),
                "type": "agent_state"
            }
        )
    
    async def load_agent_state(self, agent_id: str) -> Optional[dict]:
        """Load agent state"""
        return await self.backend.load(f"agent:{agent_id}:state")
    
    async def save_swarmbook(self, swarm_id: str, messages: list) -> None:
        """Save SwarmBook messages"""
        await self.backend.save(
            key=f"swarm:{swarm_id}:swarmbook",
            value=messages,
            metadata={
                "timestamp": datetime.utcnow().isoformat(),
                "type": "swarmbook",
                "count": len(messages)
            }
        )
    
    async def load_swarmbook(self, swarm_id: str) -> Optional[list]:
        """Load SwarmBook messages"""
        return await self.backend.load(f"swarm:{swarm_id}:swarmbook")
    
    async def save_credit_ledger(self, swarm_id: str, ledger: list) -> None:
        """Save credit transaction ledger"""
        await self.backend.save(
            key=f"swarm:{swarm_id}:credit_ledger",
            value=ledger,
            metadata={
                "timestamp": datetime.utcnow().isoformat(),
                "type": "credit_ledger",
                "entries": len(ledger)
            }
        )
    
    async def load_credit_ledger(self, swarm_id: str) -> Optional[list]:
        """Load credit ledger"""
        return await self.backend.load(f"swarm:{swarm_id}:credit_ledger")
    
    async def get_all_agent_credits(self, swarm_id: str) -> dict[str, float]:
        """Get current credit balances for all agents"""
        keys = await self.backend.list_keys(f"agent:*:credit")
        credits = {}
        for key in keys:
            agent_id = key.split(":")[1]
            balance = await self.backend.load(key)
            if balance is not None:
                credits[agent_id] = balance
        return credits
    
    async def get_audit_trail_for_key(self, key: str) -> list[dict]:
        """Get full audit trail for transparency"""
        return await self.backend.get_audit_trail(key)
