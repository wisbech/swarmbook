"""
Swarm - Tournament-based swarm orchestration
More candidates than members - only the fittest survive
"""
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional
import json
import random

from swarmbook.agent import Agent, AgentDNA, create_pioneer
from swarmbook.governance import Governance, ProposalType, CreditLedger


@dataclass
class Mission:
    """What the swarm is trying to achieve"""
    objective: str
    kpis: dict = field(default_factory=dict)  # name -> target
    constraints: list = field(default_factory=list)
    
    def is_achieved(self, results: dict) -> bool:
        """Check if KPIs are met"""
        for name, target in self.kpis.items():
            if name not in results:
                return False
            # For now, check if result >= target
            if results[name] < target:
                return False
        return True
    
    def to_markdown(self) -> str:
        lines = [f"# Mission: {self.objective}\n"]
        if self.kpis:
            lines.append("## KPIs\n")
            for name, target in self.kpis.items():
                lines.append(f"- {name}: {target}")
        if self.constraints:
            lines.append("\n## Constraints\n")
            for c in self.constraints:
                lines.append(f"- {c}")
        return "\n".join(lines)


@dataclass
class Swarm:
    """The swarm - manages candidates and active members"""
    mission: Mission
    
    # Candidate pool (all generated agents)
    candidates: dict[str, Agent] = field(default_factory=dict)
    
    # Active swarm (currently running - subset of candidates)
    active: dict[str, Agent] = field(default_factory=dict)
    
    # Governance
    governance: Governance = field(default_factory=Governance)
    
    # Credits
    credits: CreditLedger = field(default_factory=CreditLedger)
    
    # Config
    max_candidates: int = 20  # More candidates than members
    max_active: int = 5        # Actual swarm size
    spawn_cost: int = 5        # Credits to spawn new candidate
    
    # History
    generation: int = 0
    history: list = field(default_factory=list)
    
    def initialize(self, pioneer: Agent):
        """Initialize with pioneer agent"""
        self.candidates[pioneer.name] = pioneer
        self.active[pioneer.name] = pioneer
        self.credits.award(pioneer.name, pioneer.state.credits, "initial")
    
    def spawn_candidates(self, from_agent: str, count: int) -> list[Agent]:
        """Spawn new candidates from a winning agent"""
        parent = self.candidates.get(from_agent)
        if not parent:
            return []
        
        # Check if we can afford
        if not self.credits.spend(from_agent, self.spawn_cost * count, f"spawn {count} candidates"):
            return []
        
        new_agents = []
        for i in range(count):
            # Ensure unique name
            base_name = f"{from_agent.split('-')[0]}-{self.generation + 1:03d}"
            name = f"{base_name}-{i+1:03d}"
            
            # Create mutated offspring
            child = parent.mutate()
            child.name = name
            child.state.credits = 50  # Start with half parent's potential
            
            self.candidates[name] = child
            new_agents.append(child)
        
        return new_agents
    
    def select_active(self, rankings: list[tuple[str, float]]):
        """Select top performers as active swarm"""
        # Keep top M as active
        active_names = [name for name, _ in rankings[:self.max_active]]
        
        # Update active set
        new_active = {}
        for name in active_names:
            if name in self.candidates:
                self.candidates[name].active = True
                new_active[name] = self.candidates[name]
        
        self.active = new_active
        
        # Mark others as inactive (but keep in candidate pool)
        for name, agent in self.candidates.items():
            if name not in active_names:
                agent.active = False
    
    def cull_weakest(self, count: int = 1):
        """Remove weakest agents from candidate pool"""
        # Sort by credits (ascending)
        sorted_candidates = sorted(
            self.candidates.items(),
            key=lambda x: x[1].state.credits
        )
        
        removed = []
        for name, agent in sorted_candidates[:count]:
            if name in self.active:
                del self.active[name]
            del self.candidates[name]
            removed.append(name)
        
        return removed
    
    def propose_spawn(self, proposer: str, from_agent: str, count: int) -> str:
        """Create spawn proposal"""
        return self.governance.create_proposal(
            ProposalType.SPAWN,
            f"Spawn {count} candidates from {from_agent}",
            f"Create {count} mutated offspring of {from_agent}",
            proposer,
            target_agent=from_agent,
            new_dna=None
        )
    
    def propose_cull(self, proposer: str, target: str) -> str:
        """Create cull proposal"""
        return self.governance.create_proposal(
            ProposalType.CULL,
            f"Cull {target}",
            f"Remove {target} from candidate pool",
            proposer,
            target_agent=target
        )
    
    def propose_mutate(self, proposer: str, target: str) -> str:
        """Create mutate proposal"""
        return self.governance.create_proposal(
            ProposalType.MUTATE,
            f"Mutate {target}",
            f"Apply random mutation to {target}'s DNA",
            proposer,
            target_agent=target
        )
    
    def process_governance(self, human_decisions: dict[str, str] = None) -> list:
        """Process all pending proposals"""
        human_decisions = human_decisions or {}
        executed = []
        
        for proposal in self.governance.get_pending():
            # Auto-vote: active agents vote based on their credits
            for name, agent in self.active.items():
                # More credits = more voting power (but cap at 3 votes)
                votes = min(3, int(agent.state.credits / 50) + 1)
                for _ in range(votes):
                    self.governance.vote(proposal.id, name, "yes")
            
            # Process
            human_decision = human_decisions.get(proposal.id)
            if self.governance.process_proposal(proposal.id, human_decision):
                # Execute approved proposal
                if proposal.proposal_type == ProposalType.SPAWN:
                    self.spawn_candidates(
                        proposal.target_agent, 
                        1  # Spawn 1 for now
                    )
                    executed.append(f"Spawned from {proposal.target_agent}")
                
                elif proposal.proposal_type == ProposalType.CULL:
                    if proposal.target_agent in self.candidates:
                        del self.candidates[proposal.target_agent]
                        if proposal.target_agent in self.active:
                            del self.active[proposal.target_agent]
                        executed.append(f"Culled {proposal.target_agent}")
                
                elif proposal.proposal_type == ProposalType.MUTATE:
                    if proposal.target_agent in self.candidates:
                        mutated = self.candidates[proposal.target_agent].mutate()
                        self.candidates[mutated.name] = mutated
                        executed.append(f"Mutated {proposal.target_agent}")
        
        return executed
    
    def get_rankings(self) -> list[tuple[str, float]]:
        """Rank candidates by fitness (credits as proxy)"""
        # Could be more sophisticated - use actual KPIs
        rankings = []
        for name, agent in self.candidates.items():
            # Fitness = credits + win_rate bonus
            fitness = agent.state.credits * (1 + agent.win_rate * 0.5)
            rankings.append((name, fitness))
        
        return sorted(rankings, key=lambda x: -x[1])
    
    def to_markdown(self) -> str:
        """Full swarm state as markdown"""
        lines = ["# SwarmBook\n"]
        
        # Mission
        lines.append(self.mission.to_markdown())
        lines.append("")
        
        # Generation
        lines.append(f"## Generation: {self.generation}\n")
        
        # Active
        lines.append("## Active Swarm\n")
        for name, agent in self.active.items():
            lines.append(f"- **{name}** (credits: {agent.state.credits:.1f}, wins: {agent.state.wins}, losses: {agent.state.losses}, win_rate: {agent.win_rate:.1%})")
        lines.append("")
        
        # Candidates
        lines.append(f"## Candidates: {len(self.candidates)} / {self.max_candidates}\n")
        
        # Governance
        lines.append(self.governance.to_markdown())
        lines.append("")
        
        # Credits
        lines.append(self.credits.to_markdown())
        
        return "\n".join(lines)
    
    def save(self, directory: Path):
        """Save swarm state to directory"""
        directory.mkdir(parents=True, exist_ok=True)
        
        # Save mission
        (directory / "mission.md").write_text(self.mission.to_markdown())
        
        # Save swarmbook
        (directory / "swarmbook.md").write_text(self.to_markdown())
        
        # Save candidates as individual markdown files
        agents_dir = directory / "agents"
        agents_dir.mkdir(exist_ok=True)
        
        for name, agent in self.candidates.items():
            (agents_dir / f"{name}.md").write_text(agent.to_markdown())
        
        # Save governance
        gov_data = {
            'proposals': [
                {
                    'id': p.id,
                    'type': p.proposal_type.value,
                    'title': p.title,
                    'status': p.status,
                    'votes': p.votes
                }
                for p in self.governance.proposals
            ]
        }
        (directory / "governance.json").write_text(json.dumps(gov_data, indent=2))
        
        # Save credits
        credit_data = {
            'balances': self.credits.balances,
            'transactions': self.credits.transactions[-100:]  # Last 100
        }
        (directory / "credits.json").write_text(json.dumps(credit_data, indent=2))
    
    @classmethod
    def load(cls, directory: Path) -> "Swarm":
        """Load swarm state from directory"""
        # Load mission
        mission_md = (directory / "mission.md").read_text()
        # Parse mission (simplified)
        kpis = {}
        for line in mission_md.split('\n'):
            if ':' in line and not line.startswith('#'):
                k, v = line.split(':', 1)
                if k.strip() in ['profit_percentage', 'sharpe_ratio', 'max_drawdown']:
                    kpis[k.strip()] = float(v.strip())
        
        mission = Mission(
            objective="Trading Bot",
            kpis=kpis
        )
        
        swarm = cls(mission=mission)
        
        # Load agents
        agents_dir = directory / "agents"
        if agents_dir.exists():
            for md_file in agents_dir.glob("*.md"):
                agent = Agent.from_markdown(md_file)
                swarm.candidates[agent.name] = agent
                if agent.active:
                    swarm.active[agent.name] = agent
        
        # Load credits
        credit_file = directory / "credits.json"
        if credit_file.exists():
            data = json.loads(credit_file.read_text())
            swarm.credits.balances = data.get('balances', {})
        
        return swarm
