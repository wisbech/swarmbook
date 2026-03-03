"""
Agent - Markdown-defined autonomous agents with DNA
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
import random
import re


@dataclass
class AgentDNA:
    """Genetic traits - what defines an agent"""
    strategy: str = "momentum"  # momentum, mean_reversion, breakout
    risk_tolerance: str = "medium"  # low, medium, high
    position_size: float = 0.1  # 0.0 - 1.0
    stop_loss: float = 0.05  # 0-1
    take_profit: float = 0.10  # 0-1
    entry_lookback: int = 20  # bars to look back
    exit_lookback: int = 5
    
    def mutate(self, rate: float = 0.2) -> "AgentDNA":
        """Create mutated copy"""
        import copy
        new = copy.deepcopy(self)
        
        # Pick one field to mutate
        field = random.choice([
            'strategy', 'risk_tolerance', 'position_size', 
            'stop_loss', 'take_profit', 'entry_lookback', 'exit_lookback'
        ])
        
        if field == 'strategy':
            new.strategy = random.choice(['momentum', 'mean_reversion', 'breakout'])
        elif field == 'risk_tolerance':
            new.risk_tolerance = random.choice(['low', 'medium', 'high'])
        elif field == 'position_size':
            new.position_size = max(0.01, min(1.0, new.position_size * random.uniform(0.7, 1.5)))
        elif field == 'stop_loss':
            new.stop_loss = max(0.01, min(0.5, new.stop_loss * random.uniform(0.7, 1.5)))
        elif field == 'take_profit':
            new.take_profit = max(0.01, min(1.0, new.take_profit * random.uniform(0.7, 1.5)))
        elif field == 'entry_lookback':
            new.entry_lookback = max(5, min(100, int(new.entry_lookback * random.uniform(0.8, 1.2))))
        elif field == 'exit_lookback':
            new.exit_lookback = max(2, min(50, int(new.exit_lookback * random.uniform(0.8, 1.2))))
        
        return new
    
    def to_dict(self) -> dict:
        return {
            'strategy': self.strategy,
            'risk_tolerance': self.risk_tolerance,
            'position_size': self.position_size,
            'stop_loss': self.stop_loss,
            'take_profit': self.take_profit,
            'entry_lookback': self.entry_lookback,
            'exit_lookback': self.exit_lookback,
        }


@dataclass
class AgentState:
    """Runtime state"""
    credits: float = 100.0
    wins: int = 0
    losses: int = 0
    stuck_counter: int = 0
    last_action: str = "none"
    last_action_count: int = 0
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_update: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class Agent:
    """Complete agent: name + DNA + state"""
    name: str
    dna: AgentDNA
    state: AgentState = field(default_factory=AgentState)
    behavior_rules: list[str] = field(default_factory=list)
    active: bool = True
    
    @property
    def win_rate(self) -> float:
        total = self.state.wins + self.state.losses
        return self.state.wins / total if total > 0 else 0.5
    
    @property
    def profit_factor(self) -> float:
        return self.state.wins / max(1, self.state.losses)
    
    def think(self, market_data: dict) -> str:
        """Simple decision logic based on DNA"""
        # Simple momentum strategy for now
        # Returns: "buy", "sell", "hold"
        
        price = market_data.get('price', 100)
        ma_fast = market_data.get('ma_fast', price)
        ma_slow = market_data.get('ma_slow', price)
        
        if ma_fast > ma_slow * 1.01:  # Uptrend
            action = "buy"
        elif ma_fast < ma_slow * 0.99:  # Downtrend
            action = "sell"
        else:
            action = "hold"
        
        # Check if stuck
        if action == self.state.last_action:
            self.state.last_action_count += 1
            if self.state.last_action_count >= 3:
                self.state.stuck_counter += 1
                self.state.last_action_count = 0
        else:
            self.state.last_action_count = 1
        
        self.state.last_action = action
        self.state.last_update = datetime.now(timezone.utc)
        
        return action
    
    def apply_behavior_rules(self, kpis: dict):
        """Apply behavior rules based on KPIs"""
        win_rate = self.win_rate
        drawdown = kpis.get('drawdown', 0)
        
        # Rule: IF win_rate > 0.6 THEN increase position_size
        if win_rate > 0.6:
            self.dna.position_size = min(1.0, self.dna.position_size + 0.05)
        
        # Rule: IF drawdown > 0.15 THEN reduce position
        if drawdown > 0.15:
            self.dna.position_size = max(0.01, self.dna.position_size - 0.1)
        
        # Rule: IF stuck THEN mutate
        if self.state.stuck_counter > 5:
            self.mutate()
            self.state.stuck_counter = 0
    
    def mutate(self) -> "Agent":
        """Create mutated offspring"""
        new_dna = self.dna.mutate()
        new_name = f"{self.name}-m{self.state.stuck_counter}"
        return Agent(
            name=new_name,
            dna=new_dna,
            state=AgentState(credits=50),  # Start with less credits
            behavior_rules=self.behavior_rules.copy(),
            active=True
        )
    
    def reset_stuck(self):
        """Reset stuck counter after mutation or new action"""
        self.state.stuck_counter = 0
        self.state.last_action_count = 0
    
    def to_markdown(self) -> str:
        """Serialize to markdown"""
        return f"""# Agent: {self.name}
## DNA
strategy: {self.dna.strategy}
risk_tolerance: {self.dna.risk_tolerance}
position_size: {self.dna.position_size:.3f}
stop_loss: {self.dna.stop_loss:.3f}
take_profit: {self.dna.take_profit:.3f}
entry_lookback: {self.dna.entry_lookback}
exit_lookback: {self.dna.exit_lookback}

## State
credits: {self.state.credits:.2f}
wins: {self.state.wins}
losses: {self.state.losses}
stuck_counter: {self.state.stuck_counter}
last_action: {self.state.last_action}
created: {self.state.created_at.isoformat()}
last_update: {self.state.last_update.isoformat()}

## Behavior Rules
{chr(10).join(self.behavior_rules) if self.behavior_rules else "(none)"}

## Status
active: {self.active}
win_rate: {self.win_rate:.2%}
"""
    
    @classmethod
    def from_markdown(cls, path: Path) -> "Agent":
        """Parse from markdown file"""
        content = path.read_text()
        
        # Extract name
        name_match = re.search(r'^# Agent: (.+)$', content, re.MULTILINE)
        name = name_match.group(1) if name_match else path.stem
        
        # Parse DNA section
        dna = AgentDNA()
        dna_match = re.search(r'^## DNA$(.+?)(?=^##|\Z)', content, re.MULTILINE | re.DOTALL)
        if dna_match:
            for line in dna_match.group(1).strip().split('\n'):
                if ':' in line:
                    key, val = line.split(':', 1)
                    key, val = key.strip(), val.strip()
                    if hasattr(dna, key):
                        if key in ['position_size', 'stop_loss', 'take_profit']:
                            setattr(dna, key, float(val))
                        elif key in ['entry_lookback', 'exit_lookback']:
                            setattr(dna, key, int(val))
                        else:
                            setattr(dna, key, val)
        
        # Parse State section
        state = AgentState()
        state_match = re.search(r'^## State$(.+?)(?=^##|\Z)', content, re.MULTILINE | re.DOTALL)
        if state_match:
            for line in state_match.group(1).strip().split('\n'):
                if ':' in line:
                    key, val = line.split(':', 1)
                    key, val = key.strip(), val.strip()
                    if hasattr(state, key):
                        if key in ['credits', 'wins', 'losses', 'stuck_counter']:
                            setattr(state, key, float(val) if key == 'credits' else int(val))
                        elif key in ['created', 'last_update']:
                            # Parse ISO date string
                            try:
                                setattr(state, key, datetime.fromisoformat(val))
                            except:
                                setattr(state, key, val)
                        else:
                            setattr(state, key, val)
        
        # Parse status
        active = True
        active_match = re.search(r'^active: (.+)$', content, re.MULTILINE)
        if active_match:
            active = active_match.group(1).lower() == 'true'
        
        return cls(name=name, dna=dna, state=state, active=active)


def create_pioneer(name: str = "pioneer") -> Agent:
    """Create the original agent"""
    return Agent(
        name=name,
        dna=AgentDNA(),
        state=AgentState(credits=100),
        behavior_rules=[
            "IF win_rate > 0.6 THEN increase position_size by 0.05",
            "IF drawdown > 0.15 THEN reduce position_size by 0.1",
            "IF stuck_counter > 5 THEN mutate_random_dna",
        ]
    )
