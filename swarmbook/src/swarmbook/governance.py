"""
Governance - Simple voting for swarm decisions
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from pathlib import Path
import json


class ProposalStatus(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    VETOED = "vetoed"


class ProposalType(Enum):
    SPAWN = "spawn"      # Create new candidate
    CULL = "cull"        # Remove agent
    MUTATE = "mutate"    # Mutate agent DNA
    VOTE = "vote"        # General vote


@dataclass
class Proposal:
    """A proposal for swarm to vote on"""
    id: str
    proposal_type: ProposalType
    title: str
    description: str
    target_agent: Optional[str] = None  # For cull/mutate
    new_dna: Optional[dict] = None  # For spawn
    proposer: str = ""
    
    votes: dict[str, str] = field(default_factory=dict)  # agent -> yes/no
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    status: ProposalStatus = ProposalStatus.PENDING
    
    def add_vote(self, agent: str, vote: str):
        self.votes[agent] = vote
    
    def tally(self) -> dict:
        yes = sum(1 for v in self.votes.values() if v.lower() == 'yes')
        no = sum(1 for v in self.votes.values() if v.lower() == 'no')
        return {'yes': yes, 'no': no, 'total': yes + no}
    
    def is_approved(self) -> bool:
        tally = self.tally()
        if tally['total'] == 0:
            return False
        return tally['yes'] > tally['no']  # Simple majority


@dataclass
class Governance:
    """Simple governance engine"""
    proposals: list[Proposal] = field(default_factory=list)
    human_can_veto: bool = True
    vetoed: list[str] = field(default_factory=list)  # proposal IDs
    
    def create_proposal(self, proposal_type: ProposalType, title: str, 
                       description: str, proposer: str,
                       target_agent: Optional[str] = None,
                       new_dna: Optional[dict] = None) -> str:
        """Create new proposal"""
        proposal_id = f"{proposal_type.value}-{len(self.proposals)+1}"
        proposal = Proposal(
            id=proposal_id,
            proposal_type=proposal_type,
            title=title,
            description=description,
            proposer=proposer,
            target_agent=target_agent,
            new_dna=new_dna
        )
        self.proposals.append(proposal)
        return proposal_id
    
    def vote(self, proposal_id: str, agent: str, vote: str) -> bool:
        """Add vote to proposal"""
        for p in self.proposals:
            if p.id == proposal_id:
                p.add_vote(agent, vote)
                return True
        return False
    
    def process_proposal(self, proposal_id: str, human_decision: Optional[str] = None) -> bool:
        """Process proposal: check votes, apply human veto"""
        for p in self.proposals:
            if p.id == proposal_id:
                if p.status != ProposalStatus.PENDING:
                    return False

                # Check votes
                if not p.is_approved():
                    p.status = ProposalStatus.REJECTED
                    return False

                # Check human veto
                if self.human_can_veto and human_decision:
                    if human_decision.lower() in ('no', 'veto'):
                        p.status = ProposalStatus.VETOED
                        self.vetoed.append(proposal_id)
                        return False

                p.status = ProposalStatus.APPROVED
                return True

        return False

    def get_pending(self) -> list[Proposal]:
        return [p for p in self.proposals if p.status == ProposalStatus.PENDING]
    
    def to_markdown(self) -> str:
        """Serialize governance state"""
        lines = ["# Governance\n"]
        
        pending = self.get_pending()
        if pending:
            lines.append("## Pending Proposals\n")
            for p in pending:
                tally = p.tally()
                lines.append(f"- **{p.id}**: {p.title}")
                lines.append(f"  - Type: {p.proposal_type.value}")
                lines.append(f"  - Votes: yes={tally['yes']}, no={tally['no']}")
                lines.append(f"  - Status: {p.status}\n")
        
        return "\n".join(lines)


@dataclass
class CreditLedger:
    """Simple credit tracking"""
    balances: dict[str, float] = field(default_factory=dict)
    transactions: list[dict] = field(default_factory=list)
    max_transactions: int = 1000  # Limit to prevent unbounded growth

    def _add_transaction(self, agent: str, amount: float, reason: str):
        """Add transaction with automatic pruning"""
        from datetime import timezone
        self.transactions.append({
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'agent': agent,
            'amount': amount,
            'reason': reason
        })
        # Prune old transactions if over limit
        if len(self.transactions) > self.max_transactions:
            self.transactions = self.transactions[-self.max_transactions:]

    def award(self, agent: str, amount: float, reason: str):
        """Award credits to agent"""
        self.balances[agent] = self.balances.get(agent, 0) + amount
        self._add_transaction(agent, amount, reason)

    def spend(self, agent: str, amount: float, reason: str) -> bool:
        """Spend credits - returns False if insufficient"""
        current = self.balances.get(agent, 0)
        if current < amount:
            return False
        self.balances[agent] = current - amount
        self._add_transaction(agent, -amount, reason)
        return True
    
    def get_votes(self, agent: str) -> float:
        """Get voting power (1 credit = 1 vote)"""
        return self.balances.get(agent, 0)
    
    def to_markdown(self) -> str:
        """Serialize credits"""
        lines = ["# Credit Ledger\n"]
        
        total = sum(self.balances.values())
        lines.append(f"Total Credits: {total:.2f}\n")
        lines.append("## Balances\n")
        
        for agent, balance in sorted(self.balances.items(), key=lambda x: -x[1]):
            lines.append(f"- {agent}: {balance:.2f}")
        
        return "\n".join(lines)
