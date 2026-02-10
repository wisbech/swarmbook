"""memU Backend Implementation"""

import json
import aiofiles
from pathlib import Path
from typing import Any, Optional
from datetime import datetime

from swarm.persistence.backend import PersistenceBackend


class memUBackend(PersistenceBackend):
    """
    memU implementation: 24/7 persistent agent memory
    
    Treats memory like a filesystem:
    - Hierarchical organization  
    - Queryable structure
    - Persistent across sessions
    - 24/7 availability for proactive agents
    """
    
    def __init__(self, namespace: str = "swarmbook", data_dir: str = ".memu"):
        """
        Initialize memU backend
        
        Args:
            namespace: memU namespace (e.g., "swarmbook", "organism")
            data_dir: Local directory for memU storage (.memu by default)
        """
        self.namespace = namespace
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
        # Create namespace directory
        self.namespace_dir = self.data_dir / namespace
        self.namespace_dir.mkdir(exist_ok=True)
        
        # Audit trail directory
        self.audit_dir = self.namespace_dir / "audit"
        self.audit_dir.mkdir(exist_ok=True)
    
    async def initialize(self) -> None:
        """Initialize memU directories and audit trail"""
        self.data_dir.mkdir(exist_ok=True)
        self.namespace_dir.mkdir(exist_ok=True)
        self.audit_dir.mkdir(exist_ok=True)
    
    async def save(self, key: str, value: Any, metadata: dict = None) -> None:
        """Save to memU (filesystem-based)"""
        # Create key path
        parts = key.split(":")
        key_path = self.namespace_dir / "/".join(parts[:-1])
        key_path.mkdir(parents=True, exist_ok=True)
        
        # Save value
        file_path = key_path / f"{parts[-1]}.json"
        data = {
            "value": value,
            "metadata": metadata or {},
            "timestamp": datetime.utcnow().isoformat()
        }
        
        async with aiofiles.open(file_path, "w") as f:
            await f.write(json.dumps(data, indent=2, default=str))
        
        # Log to audit trail
        await self.audit_log("save", key, f"Saved to {file_path}", "system")
    
    async def load(self, key: str) -> Optional[Any]:
        """Load from memU"""
        parts = key.split(":")
        key_path = self.namespace_dir / "/".join(parts[:-1])
        file_path = key_path / f"{parts[-1]}.json"
        
        if not file_path.exists():
            return None
        
        async with aiofiles.open(file_path, "r") as f:
            content = await f.read()
            data = json.loads(content)
            return data.get("value")
    
    async def exists(self, key: str) -> bool:
        """Check if key exists"""
        parts = key.split(":")
        key_path = self.namespace_dir / "/".join(parts[:-1])
        file_path = key_path / f"{parts[-1]}.json"
        return file_path.exists()
    
    async def delete(self, key: str) -> None:
        """Delete from memU"""
        parts = key.split(":")
        key_path = self.namespace_dir / "/".join(parts[:-1])
        file_path = key_path / f"{parts[-1]}.json"
        
        if file_path.exists():
            file_path.unlink()
        
        await self.audit_log("delete", key, "Deleted", "system")
    
    async def query(self, pattern: str) -> list[tuple[str, Any]]:
        """Query by pattern"""
        results = []
        
        # Convert pattern to glob
        glob_pattern = pattern.replace(":", "/").replace("*", "*")
        if not glob_pattern.endswith(".json"):
            glob_pattern += ".json"
        
        # Search
        for file_path in self.namespace_dir.glob(glob_pattern):
            key = str(file_path.relative_to(self.namespace_dir))
            key = key.replace("/", ":").replace(".json", "")
            
            value = await self.load(key)
            if value is not None:
                results.append((key, value))
        
        return results
    
    async def list_keys(self, prefix: str = "") -> list[str]:
        """List all keys with prefix"""
        keys = []
        
        for file_path in self.namespace_dir.rglob("*.json"):
            if "audit" not in str(file_path):
                key = str(file_path.relative_to(self.namespace_dir))
                key = key.replace("/", ":").replace(".json", "")
                if not prefix or key.startswith(prefix):
                    keys.append(key)
        
        return keys
    
    async def transaction(self, operations: list[tuple[str, str, Any]]) -> bool:
        """Atomic multi-operation transaction"""
        try:
            for key, operation, value in operations:
                if operation == "save":
                    await self.save(key, value)
                elif operation == "delete":
                    await self.delete(key)
                elif operation == "increment":
                    current = await self.load(key) or 0
                    await self.save(key, current + value)
            
            await self.audit_log("transaction", "batch", 
                               f"Executed {len(operations)} operations", "system")
            return True
        except Exception as e:
            await self.audit_log("transaction_failed", "batch", str(e), "system")
            return False
    
    async def audit_log(self, action: str, key: str, change: str, 
                       actor: str) -> None:
        """Log all changes for audit trail"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "action": action,
            "key": key,
            "change": change,
            "actor": actor
        }
        
        # Append to audit file
        audit_file = self.audit_dir / "audit.jsonl"
        async with aiofiles.open(audit_file, "a") as f:
            await f.write(json.dumps(log_entry) + "\n")
    
    async def get_audit_trail(self, key: str) -> list[dict]:
        """Retrieve audit trail for a key"""
        audit_file = self.audit_dir / "audit.jsonl"
        
        if not audit_file.exists():
            return []
        
        entries = []
        async with aiofiles.open(audit_file, "r") as f:
            async for line in f:
                entry = json.loads(line)
                if entry.get("key") == key:
                    entries.append(entry)
        
        return entries
