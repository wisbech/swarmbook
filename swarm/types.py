"""Type definitions for SwarmBook"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class BotRole(str, Enum):
    """Bot specialization roles"""
    PIONEER = "pioneer"  # Seed agent
    CODE = "code"  # Code generation/review
    TEST = "test"  # Testing and QA
    REVIEW = "review"  # Code review
    DOCS = "docs"  # Documentation
    SECURITY = "security"  # Security scanning
    DEVOPS = "devops"  # Deployment/infrastructure
    GENERAL = "general"  # General-purpose


class MessageType(str, Enum):
    """Types of messages in SwarmBook"""
    HYPOTHESIS = "hypothesis"  # "I propose..."
    VOTE = "vote"  # Approval/rejection
    RESULT = "result"  # Execution outcome
    KPI_REPORT = "kpi_report"  # KPI measurement
    MISSION_PIVOT = "mission_pivot"  # Mission change proposal
    BOT_SPAWN = "bot_spawn"  # New bot proposal
    DECISION = "decision"  # Final decision (user or council)


class VoteType(str, Enum):
    """Vote options"""
    APPROVE = "approve"
    REJECT = "reject"
    ABSTAIN = "abstain"


@dataclass
class BotTraits:
    """Genetic traits inherited by bots"""
    optimization_strategy: str = "gradient_descent"  # How the bot approaches problems
    learning_rate: float = 0.1  # How fast it adapts
    mutation_rate: float = 0.05  # How much offspring differ
    risk_tolerance: str = "moderate"  # conservative, moderate, aggressive
    specialization: BotRole = BotRole.GENERAL  # Current role
    
    def mutate(self) -> "BotTraits":
        """Create mutated offspring traits"""
        import random
        return BotTraits(
            optimization_strategy=random.choice([
                self.optimization_strategy,
                "monte_carlo",
                "evolutionary"
            ]),
            learning_rate=self.learning_rate * random.uniform(0.8, 1.2),
            mutation_rate=self.mutation_rate * random.uniform(0.8, 1.2),
            risk_tolerance=self.risk_tolerance,
            specialization=self.specialization,
        )


@dataclass
class Agent:
    """A bot in the swarm"""
    id: str
    name: str
    role: BotRole
    traits: BotTraits
    credit: float = 0.0
    parent_id: Optional[str] = None  # Pioneer bot has None
    created_at: datetime = field(default_factory=datetime.utcnow)
    success_count: int = 0
    failure_count: int = 0
    
    def is_pioneer(self) -> bool:
        return self.parent_id is None


@dataclass
class Message:
    """A message in SwarmBook"""
    id: str
    timestamp: datetime
    agent_id: str
    agent_name: str
    message_type: MessageType
    content: str
    
    # Metadata
    kpi_impact: dict = field(default_factory=dict)  # {"metric": "test_coverage", "expected": 0.9}
    requires_bot_spawn: bool = False
    bot_proposal: Optional[dict] = None  # {"name": "...", "role": "..."}
    
    # Voting
    votes: dict = field(default_factory=dict)  # {"agent_id": VoteType}
    status: str = "pending"  # pending, approved, rejected, archived
    
    # Credit
    credit_earned: float = 0.0
    persisted: bool = False  # True = moved to storage


@dataclass
class KPIResult:
    """Measurement of a KPI"""
    name: str
    current_value: float
    target_value: float
    unit: str = ""
    achieved: bool = False
    improvement: float = 0.0  # % change from previous


@dataclass
class Mission:
    """User-defined mission statement"""
    objective: str  # What are we building?
    kpis: dict = field(default_factory=dict)  # {name: target_value}
    constraints: list = field(default_factory=list)  # ["Must use Python", ...]
    background: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    pivot_history: list = field(default_factory=list)  # [(timestamp, change, approved_by)]
    
    def to_prompt(self) -> str:
        """Format mission for Claude prompt"""
        return f"""
## Mission
Objective: {self.objective}

KPIs: {', '.join(f'{k}: {v}' for k, v in self.kpis.items())}

Constraints: {', '.join(self.constraints)}

Background: {self.background}
""".strip()


@dataclass
class CreditTransaction:
    """Record of credit earned/spent"""
    timestamp: datetime
    agent_id: str
    amount: float
    reason: str  # "kpi_achievement", "bot_spawn", "proposal_approved", etc.
    related_message_id: Optional[str] = None


@dataclass
class VotingProposal:
    """A proposal up for vote"""
    id: str
    timestamp: datetime
    proposer_id: str
    proposal_type: MessageType  # bot_spawn, mission_pivot, etc.
    content: str
    voting_window_until: datetime
    votes: dict = field(default_factory=dict)  # {agent_id: VoteType}
    status: str = "open"  # open, approved, rejected
