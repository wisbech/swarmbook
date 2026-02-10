"""Credit system - agents earn credits, vote on changes"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from swarm.types import CreditTransaction


@dataclass
class CreditSystem:
    """Manages credit economy in the swarm"""
    
    accounts: dict[str, float] = field(default_factory=dict)  # agent_id -> balance
    ledger: list[CreditTransaction] = field(default_factory=list)
    
    def create_account(self, agent_id: str, initial_credit: float = 0.0):
        """Create a new agent credit account"""
        if agent_id not in self.accounts:
            self.accounts[agent_id] = initial_credit
            if initial_credit > 0:
                self.ledger.append(CreditTransaction(
                    timestamp=datetime.utcnow(),
                    agent_id=agent_id,
                    amount=initial_credit,
                    reason="initial_allocation"
                ))
    
    def award_credit(self, agent_id: str, amount: float, reason: str, 
                    related_message_id: Optional[str] = None):
        """Award credit to an agent"""
        if agent_id not in self.accounts:
            self.create_account(agent_id)
        
        self.accounts[agent_id] += amount
        self.ledger.append(CreditTransaction(
            timestamp=datetime.utcnow(),
            agent_id=agent_id,
            amount=amount,
            reason=reason,
            related_message_id=related_message_id
        ))
    
    def spend_credit(self, agent_id: str, amount: float, reason: str) -> bool:
        """Spend credit (for bot spawning, proposals, etc.)"""
        if agent_id not in self.accounts:
            return False
        
        if self.accounts[agent_id] < amount:
            return False
        
        self.accounts[agent_id] -= amount
        self.ledger.append(CreditTransaction(
            timestamp=datetime.utcnow(),
            agent_id=agent_id,
            amount=-amount,
            reason=reason
        ))
        return True
    
    def get_balance(self, agent_id: str) -> float:
        """Get agent's credit balance"""
        return self.accounts.get(agent_id, 0.0)
    
    def get_voting_weight(self, agent_id: str, total_agents: int) -> float:
        """Calculate voting power based on credit
        
        Simple: 1 credit = 1 vote weight
        Could become more sophisticated (logarithmic, capped, etc.)
        """
        balance = self.get_balance(agent_id)
        return balance / max(1.0, sum(self.accounts.values())) if self.accounts else 0.0
    
    def distribute_credit(self, agent_ids: list[str], total_amount: float, 
                         reason: str, weights: Optional[dict[str, float]] = None):
        """Distribute credit among multiple agents
        
        weights: optional dict of {agent_id: weight} for proportional distribution
        """
        if weights is None:
            # Equal distribution
            amount_per_agent = total_amount / len(agent_ids) if agent_ids else 0
            for agent_id in agent_ids:
                self.award_credit(agent_id, amount_per_agent, reason)
        else:
            # Weighted distribution
            total_weight = sum(weights.get(aid, 0) for aid in agent_ids)
            if total_weight > 0:
                for agent_id in agent_ids:
                    weight = weights.get(agent_id, 0)
                    amount = (weight / total_weight) * total_amount
                    if amount > 0:
                        self.award_credit(agent_id, amount, reason)
    
    def transaction_history(self, agent_id: str) -> list[CreditTransaction]:
        """Get transaction history for an agent"""
        return [t for t in self.ledger if t.agent_id == agent_id]
    
    def audit_trail(self) -> str:
        """Human-readable audit trail"""
        lines = ["Credit System Audit Trail:\n"]
        for txn in sorted(self.ledger, key=lambda t: t.timestamp):
            sign = "+" if txn.amount > 0 else ""
            lines.append(
                f"  {txn.timestamp.isoformat()} | "
                f"{txn.agent_id}: {sign}{txn.amount:.2f} | {txn.reason}"
            )
        return "\n".join(lines)
    
    def summary(self) -> str:
        """Summary of current credit state"""
        total = sum(self.accounts.values())
        return f"""
Credit System Summary:
  Total credit in circulation: {total:.2f}
  Active agents: {len(self.accounts)}
  
Top credit holders:
""" + "\n".join([
    f"  {agent_id}: {balance:.2f}"
    for agent_id, balance in sorted(self.accounts.items(), 
                                    key=lambda x: x[1], reverse=True)[:5]
])
