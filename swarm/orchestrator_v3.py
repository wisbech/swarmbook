"""
v3 Full-Stack Orchestrator
Integrates persistence, governance, decisions, and execution layers
"""

from dataclasses import dataclass
from typing import Optional
from datetime import datetime
import asyncio
import json

from swarm.types import Mission, Agent, Message
from swarm.persistence import MemoryStore
from swarm.governance import GovernanceEngine, Amendment
from swarm.decisions import DecisionCoordinator
from swarm.execution import ExecutionBackend


@dataclass
class SwarmState:
    """Snapshot of swarm state at a point in time"""
    timestamp: datetime
    agent_count: int
    total_credits: float
    mission_status: str
    decision_count: int
    constitution_version: int
    memU_keys: list[str]  # persisted keys


class OrchestratorV3:
    """
    Full-stack orchestrator combining all layers
    
    SOLID: Depends on abstractions (interfaces), not concrete implementations
    Can swap:
    - PersistenceBackend: filesystem, Redis, PostgreSQL
    - GovernanceBackend: 2/3 vote, weighted vote, monarchy, etc.
    - ExecutionBackend: Docker, Podman, local
    
    Flow:
    1. Load state from memU
    2. Agent processes messages
    3. Propose amendments (governance vote)
    4. Decision coordinator handles conflicts
    5. Execute code in containers
    6. Measure KPIs
    7. Save state back to memU
    """
    
    def __init__(self,
                 mission: Mission,
                 persistence: MemoryStore,
                 governance: GovernanceEngine,
                 decision_coordinator: DecisionCoordinator,
                 execution_backend: ExecutionBackend,
                 user_approval_callback=None):
        """
        Initialize v3 orchestrator
        
        Args:
            mission: The mission driving the swarm
            persistence: MemoryStore instance for state persistence
            governance: GovernanceEngine for voting
            decision_coordinator: DecisionCoordinator for conflict resolution
            execution_backend: ExecutionBackend (Docker/Podman)
            user_approval_callback: async callable for user voting
        """
        self.mission = mission
        self.persistence = persistence
        self.governance = governance
        self.decision_coordinator = decision_coordinator
        self.execution = execution_backend
        self.user_approval_callback = user_approval_callback
        
        self.agents: dict[str, Agent] = {}
        self.swarmbook: list[Message] = []
        self.state_history: list[SwarmState] = []
        
        # Bind orchestrator to coordinator
        if self.decision_coordinator:
            self.decision_coordinator.orchestrator = self
            self.decision_coordinator.governance_engine = self.governance
    
    async def initialize(self) -> None:
        """
        Load state from persistence or create fresh
        """
        # Try to load existing state
        try:
            agents = await self.persistence.load_agents()
            self.agents = agents
        except:
            self.agents = {}
        
        # Load swarmbook
        try:
            self.swarmbook = await self.persistence.load_swarmbook()
        except:
            self.swarmbook = []
        
        # Load governance state
        try:
            constitution = await self.persistence.load_constitution()
            self.governance.constitution = constitution
        except:
            # Create fresh constitution
            self.governance.constitution.amendments = []
    
    async def step(self, max_iterations: int = 1) -> SwarmState:
        """
        Single step of the swarm
        
        1. Each agent processes messages and updates state
        2. Agents can propose amendments (governance)
        3. Governance votes on amendments
        4. Decision coordinator handles conflicts
        5. Approved amendments execute
        6. KPIs measured
        7. State saved to memU
        8. Return state snapshot
        """
        
        state_snapshot = SwarmState(
            timestamp=datetime.utcnow(),
            agent_count=len(self.agents),
            total_credits=sum(a.credits for a in self.agents.values()),
            mission_status="running",
            decision_count=len(self.decision_coordinator.decisions),
            constitution_version=len(self.governance.constitution.amendments),
            memU_keys=[]  # Will populate below
        )
        
        # Phase 1: Persist current state
        await self._persist_state()
        state_snapshot.memU_keys = await self._get_memU_keys()
        
        # Phase 2: Process governance amendments
        await self._process_amendments()
        
        # Phase 3: Handle active conflicts
        await self._handle_conflicts()
        
        # Phase 4: Execute agent code
        for agent_id, agent in self.agents.items():
            if agent.status == "active":
                await self._execute_agent(agent)
        
        # Phase 5: Measure KPIs and update credits
        await self._measure_kpis()
        
        # Phase 6: Persist updated state
        await self._persist_state()
        
        # Phase 7: Record state history
        self.state_history.append(state_snapshot)
        
        return state_snapshot
    
    async def _persist_state(self) -> None:
        """Save all state to memU"""
        # Save agents
        for agent_id, agent in self.agents.items():
            await self.persistence.save_agent_state(agent_id, agent.__dict__)
        
        # Save swarmbook
        swarmbook_data = [
            {
                "timestamp": m.timestamp.isoformat(),
                "agent_id": m.agent_id,
                "message_type": m.message_type,
                "content": m.content
            }
            for m in self.swarmbook
        ]
        await self.persistence.save_swarmbook(swarmbook_data)
        
        # Save governance state
        amendments_data = [
            {
                "id": a.id,
                "description": a.description,
                "votes_approve": a.votes_approve,
                "votes_reject": a.votes_reject,
                "status": a.status,
                "created_at": a.created_at.isoformat(),
                "resolved_at": a.resolved_at.isoformat() if a.resolved_at else None,
                "user_approved": a.user_approved
            }
            for a in self.governance.constitution.amendments
        ]
        
        constitution_data = {
            "mission": self.mission.name,
            "created_at": datetime.utcnow().isoformat(),
            "amendments": amendments_data
        }
        await self.persistence.save_constitution(constitution_data)
    
    async def _get_memU_keys(self) -> list[str]:
        """Get list of keys stored in memU"""
        # Would query persistence backend for keys
        # For now, return constructed list
        keys = []
        for agent_id in self.agents:
            keys.append(f"agent:{agent_id}:state")
        keys.append("swarm:swarmbook")
        keys.append("swarm:constitution")
        keys.append("swarm:credit_ledger")
        return keys
    
    async def _process_amendments(self) -> None:
        """Process pending amendments with governance voting"""
        for amendment in self.governance.constitution.amendments:
            if amendment.status != "pending":
                continue
            
            # Check if amendment meets 2/3 threshold
            total_votes = amendment.votes_approve + amendment.votes_reject
            
            if total_votes > 0:
                approval_rate = amendment.votes_approve / total_votes
                
                if approval_rate >= 0.66:
                    # Met governance threshold - now need user approval
                    if self.user_approval_callback:
                        user_approved = await self.user_approval_callback(amendment)
                        if user_approved:
                            amendment.status = "approved"
                            amendment.user_approved = True
                            amendment.resolved_at = datetime.utcnow()
                        else:
                            amendment.status = "rejected"
                            amendment.resolved_at = datetime.utcnow()
    
    async def _handle_conflicts(self) -> None:
        """Handle unresolved conflicts via decision coordinator"""
        conflicts = await self.decision_coordinator.get_active_conflicts()
        
        for conflict in conflicts:
            resolution = await self.decision_coordinator.handle_conflict(conflict)
            
            if resolution == "vote":
                # Trigger voting through governance
                pass
            elif resolution == "market":
                # Trigger A2A market
                pass
            elif resolution == "split":
                # Split the swarm
                pass
    
    async def _execute_agent(self, agent: Agent) -> None:
        """Execute agent code in container"""
        # Get agent's code from persistence or last message
        if not agent.code:
            return
        
        # Execute in container
        result = await self.execution.execute_code(
            code=agent.code,
            volumes={},  # Define volumes based on mission
            timeout=30,
            env={"AGENT_ID": agent.id}
        )
        
        # Record result
        message = Message(
            timestamp=datetime.utcnow(),
            agent_id=agent.id,
            message_type="execution_result",
            content={
                "success": result.success,
                "output": result.output[:500],  # Truncate
                "duration_ms": result.duration_ms
            }
        )
        self.swarmbook.append(message)
    
    async def _measure_kpis(self) -> None:
        """Measure KPIs and award credits"""
        # Query execution results from swarmbook
        # Measure success metrics
        # Award credits to successful agents
        
        # Example: count successful executions
        successful_executions = sum(
            1 for m in self.swarmbook[-100:]  # Recent messages
            if m.message_type == "execution_result"
            and m.content.get("success", False)
        )
        
        # Award credits (simplified)
        for agent_id in self.agents:
            if successful_executions > 0:
                self.agents[agent_id].credits += 10
    
    async def run_until_convergence(self, max_iterations: int = 100,
                                    threshold: float = 0.95) -> list[SwarmState]:
        """
        Run swarm until it converges
        
        Convergence: 95% of agents agreeing on mission direction
        """
        for iteration in range(max_iterations):
            state = await self.step()
            self.state_history.append(state)
            
            # Check convergence (simplified)
            if iteration > 5:  # After initial warmup
                # Would check agent alignment here
                break
        
        return self.state_history
    
    def get_stats(self) -> dict:
        """Get current swarm statistics"""
        return {
            "agent_count": len(self.agents),
            "total_credits": sum(a.credits for a in self.agents.values()),
            "active_agents": sum(1 for a in self.agents.values() if a.status == "active"),
            "messages": len(self.swarmbook),
            "amendments": len(self.governance.constitution.amendments),
            "decisions": len(self.decision_coordinator.decisions),
            "conflicts": len(self.decision_coordinator.conflicts),
            "market_transactions": len(self.decision_coordinator.market_ledger),
        }
