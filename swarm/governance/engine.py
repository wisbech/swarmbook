"""Governance Layer - SOLID Interface"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Any


class AmendmentType(str, Enum):
    """Types of constitutional amendments"""
    MISSION_PIVOT = "mission_pivot"
    KPI_CHANGE = "kpi_change"
    BOT_ROLE_ADD = "bot_role_add"
    BOT_DEPRECATE = "bot_deprecate"
    RULE_ADD = "rule_add"
    GOVERNANCE_CHANGE = "governance_change"


@dataclass
class Amendment:
    """A proposed change to the constitution"""
    id: str
    proposer_id: str
    amendment_type: AmendmentType
    title: str
    description: str
    reasoning: str
    proposed_at: datetime = field(default_factory=datetime.utcnow)
    
    # Voting
    votes: dict[str, str] = field(default_factory=dict)  # agent_id: "approve"|"reject"|"abstain"
    voting_closes_at: Optional[datetime] = None
    
    # Result
    status: str = "pending"  # pending, approved_by_council, approved_by_user, rejected
    applied_at: Optional[datetime] = None


@dataclass
class Constitution:
    """Living document: mission + governance rules"""
    mission_objective: str
    mission_kpis: dict[str, Any]
    mission_constraints: list[str]
    mission_background: str
    
    # Amendments
    amendments: list[Amendment] = field(default_factory=list)
    amendment_threshold: float = 0.66  # 2/3 majority
    
    # Governance
    council_min_credit: float = 100.0  # To be on council
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)


class GovernanceBackend(ABC):
    """
    Abstract governance backend - SOLID Interface
    
    Handles voting, amendments, constitutional changes
    """
    
    @abstractmethod
    async def propose_amendment(self, amendment: Amendment) -> str:
        """Submit amendment, returns amendment ID"""
        pass
    
    @abstractmethod
    async def get_amendment(self, amendment_id: str) -> Optional[Amendment]:
        """Retrieve amendment by ID"""
        pass
    
    @abstractmethod
    async def add_vote(self, amendment_id: str, agent_id: str, 
                      vote: str) -> bool:
        """Add vote to amendment"""
        pass
    
    @abstractmethod
    async def tally_votes(self, amendment_id: str) -> dict:
        """Calculate voting results"""
        pass
    
    @abstractmethod
    async def apply_amendment(self, amendment_id: str) -> bool:
        """Apply amendment to constitution"""
        pass
    
    @abstractmethod
    async def request_user_approval(self, amendment: Amendment, 
                                   council_reasoning: str) -> bool:
        """Ask benevolent monarch for approval"""
        pass
    
    @abstractmethod
    async def get_constitution(self) -> Constitution:
        """Get current constitution"""
        pass
    
    @abstractmethod
    async def get_pending_amendments(self) -> list[Amendment]:
        """Get all pending amendments"""
        pass


class GovernanceEngine:
    """
    High-level governance logic
    
    Coordinates voting, amendments, user approval
    """
    
    def __init__(self, backend: GovernanceBackend, user_approval_fn=None):
        self.backend = backend
        self.user_approval_fn = user_approval_fn  # Callback for user approval
    
    async def propose_mission_pivot(self, proposer_id: str, new_objective: str, 
                                   reasoning: str) -> str:
        """Propose mission pivot"""
        amendment = Amendment(
            id=f"amend-{datetime.utcnow().isoformat()}",
            proposer_id=proposer_id,
            amendment_type=AmendmentType.MISSION_PIVOT,
            title=f"Mission Pivot: {new_objective[:50]}",
            description=f"Change mission from current to: {new_objective}",
            reasoning=reasoning
        )
        return await self.backend.propose_amendment(amendment)
    
    async def propose_kpi_change(self, proposer_id: str, kpi_name: str, 
                                new_target: float, reasoning: str) -> str:
        """Propose changing a KPI target"""
        amendment = Amendment(
            id=f"amend-{datetime.utcnow().isoformat()}",
            proposer_id=proposer_id,
            amendment_type=AmendmentType.KPI_CHANGE,
            title=f"KPI Change: {kpi_name}",
            description=f"Change {kpi_name} target to {new_target}",
            reasoning=reasoning
        )
        return await self.backend.propose_amendment(amendment)
    
    async def process_amendment(self, amendment_id: str, 
                               votes_received: dict[str, float]) -> bool:
        """
        Process amendment voting
        
        Returns: True if approved and applied
        """
        amendment = await self.backend.get_amendment(amendment_id)
        if not amendment:
            return False
        
        # Tally votes
        results = await self.backend.tally_votes(amendment_id)
        total_votes = sum(results.values())
        
        if total_votes == 0:
            return False
        
        approval_rate = results.get("approve", 0) / total_votes
        
        # Check 2/3 threshold
        if approval_rate < 0.66:
            amendment.status = "rejected"
            return False
        
        # Council approved, now ask user (benevolent monarch)
        council_reasoning = (
            f"Council voted {results['approve']}/{total_votes} approve. "
            f"Approval rate: {approval_rate:.1%}"
        )
        
        user_approved = await self.backend.request_user_approval(
            amendment, council_reasoning
        )
        
        if not user_approved:
            amendment.status = "rejected"
            return False
        
        # Apply amendment
        amendment.status = "approved_by_user"
        amendment.applied_at = datetime.utcnow()
        return await self.backend.apply_amendment(amendment_id)
    
    async def get_government_status(self) -> dict:
        """Get current governance status"""
        constitution = await self.backend.get_constitution()
        pending = await self.backend.get_pending_amendments()
        
        return {
            "mission": constitution.mission_objective,
            "kpis": constitution.mission_kpis,
            "amendments_total": len(constitution.amendments),
            "amendments_pending": len(pending),
            "council_threshold": constitution.council_min_credit
        }
