"""Decision Making Layer - SOLID Coordination"""

from dataclasses import dataclass
from typing import Optional, Callable
from datetime import datetime


@dataclass
class Decision:
    """A decision made by the coordinator"""
    id: str
    decision_type: str  # "vote", "execute", "spawn", "market_transaction"
    status: str  # pending, approved, executing, completed, failed
    created_at: datetime
    completed_at: Optional[datetime] = None


@dataclass
class Conflict:
    """A conflict between agents or proposals"""
    id: str
    description: str
    parties: list[str]  # Agent IDs in conflict
    proposals: list[str]  # Competing proposal IDs
    
    # Resolution
    resolution_type: str = "vote"  # vote, market, split_swarm
    resolution: Optional[str] = None


class DecisionCoordinator:
    """
    Coordinates decision-making across the swarm
    
    SOLID: Single responsibility - coordinate decisions
    Separate from orchestrator for clarity
    """
    
    def __init__(self, orchestrator=None, governance_engine=None):
        self.orchestrator = orchestrator
        self.governance = governance_engine
        self.decisions: list[Decision] = []
        self.conflicts: list[Conflict] = []
        self.market_ledger: list[dict] = []  # A2A market transactions
    
    async def coordinate_vote(self, proposal_id: str, 
                             swarmbook=None, credit_system=None) -> bool:
        """Coordinate a standard vote on a proposal"""
        if not swarmbook:
            return False
        
        decision = Decision(
            id=f"dec-{datetime.utcnow().isoformat()}",
            decision_type="vote",
            status="pending",
            created_at=datetime.utcnow()
        )
        
        # Wait for votes
        votes = swarmbook.get_vote_count(proposal_id)
        total = votes["approve"] + votes["reject"]
        
        if total == 0:
            decision.status = "pending"
            self.decisions.append(decision)
            return False
        
        approval_rate = votes["approve"] / total
        
        if approval_rate >= 0.66:
            decision.status = "approved"
            decision.completed_at = datetime.utcnow()
            self.decisions.append(decision)
            return True
        else:
            decision.status = "failed"
            decision.completed_at = datetime.utcnow()
            self.decisions.append(decision)
            return False
    
    async def handle_conflict(self, conflict: Conflict) -> str:
        """
        Handle agent conflicts
        
        Options:
        1. Vote (traditional) - 2/3 majority wins
        2. Market (A2A) - competing swarms transact credits
        3. Split (if unresolvable) - swarms diverge
        """
        self.conflicts.append(conflict)
        
        # For now, default to vote
        # Future: implement market resolution
        return "vote"
    
    async def market_transaction(self, from_agent_id: str, to_agent_id: str,
                                credits: float, service: str, 
                                credit_system=None) -> bool:
        """
        A2A (Agent-to-Agent) market transaction
        
        Allows swarms to buy/sell specialized services using credits
        
        Example:
        - SwarmA has CodeBot expertise
        - SwarmB needs code review
        - SwarmB pays SwarmA credits for the service
        """
        if not credit_system:
            return False
        
        # Deduct from sender
        if not credit_system.spend_credit(
            from_agent_id, 
            credits, 
            f"market_purchase: {service}"
        ):
            return False
        
        # Award to receiver
        credit_system.award_credit(
            to_agent_id,
            credits,
            f"market_sale: {service}"
        )
        
        # Log transaction
        transaction = {
            "timestamp": datetime.utcnow().isoformat(),
            "from": from_agent_id,
            "to": to_agent_id,
            "credits": credits,
            "service": service,
            "status": "completed"
        }
        self.market_ledger.append(transaction)
        
        return True
    
    async def split_swarm(self, swarm_id: str, party_a: list[str], 
                         party_b: list[str]) -> tuple[str, str]:
        """
        When conflict unresolvable: split swarm into two independent swarms
        
        Each swarm:
        - Takes its agents
        - Gets copy of credit (proportional)
        - Gets copy of mission context
        - Runs independently
        - Can trade via A2A market
        
        Returns: (swarm_a_id, swarm_b_id)
        """
        # This would trigger swarm creation for both parties
        # For now, just log the decision
        
        decision = Decision(
            id=f"split-{swarm_id}",
            decision_type="split_swarm",
            status="approved",
            created_at=datetime.utcnow(),
            completed_at=datetime.utcnow()
        )
        self.decisions.append(decision)
        
        return (f"{swarm_id}-a", f"{swarm_id}-b")
    
    async def get_decision_status(self, decision_id: str) -> Optional[Decision]:
        """Get status of a decision"""
        for decision in self.decisions:
            if decision.id == decision_id:
                return decision
        return None
    
    async def get_market_history(self) -> list[dict]:
        """Get A2A market transaction history"""
        return self.market_ledger
    
    async def get_active_conflicts(self) -> list[Conflict]:
        """Get unresolved conflicts"""
        return [c for c in self.conflicts if c.resolution is None]
