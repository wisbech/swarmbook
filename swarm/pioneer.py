"""Pioneer bot - the seed agent that spawns the swarm"""

import json
from datetime import datetime
from typing import Optional

from swarm.types import Agent, BotRole, BotTraits, Message, MessageType, Mission


class PioneerBot:
    """The missionary seed agent"""
    
    def __init__(self, agent: Agent, mission: Mission):
        self.agent = agent
        self.mission = mission
        self.state = "initialized"  # initialized, analyzing, proposing, voting, executing, learning, spawning
        self.iteration = 0
        self.proposals: list[Message] = []
        self.messages_seen: set[str] = set()
    
    def analyze_mission(self) -> str:
        """Read and internalize the mission"""
        self.state = "analyzing"
        
        # In real implementation, send to Claude
        analysis = f"""
## Mission Analysis

Objective: {self.mission.objective}

Key KPIs to track:
{json.dumps(self.mission.kpis, indent=2)}

Constraints:
{json.dumps(self.mission.constraints, indent=2)}

## Strategy

Based on my traits:
- Optimization: {self.agent.traits.optimization_strategy}
- Learning rate: {self.agent.traits.learning_rate}
- Risk tolerance: {self.agent.traits.risk_tolerance}

I will approach this mission by:
1. Breaking down objectives into testable hypotheses
2. Proposing solutions incrementally
3. Measuring KPI impact
4. Learning from failures and successes
"""
        return analysis
    
    def propose_hypothesis(self, swarmbook, credit_system) -> Optional[Message]:
        """Propose a solution hypothesis to the board"""
        self.state = "proposing"
        
        # In real implementation, send to Claude
        proposal = Message(
            id=f"msg-{self.iteration}",
            timestamp=datetime.utcnow(),
            agent_id=self.agent.id,
            agent_name=self.agent.name,
            message_type=MessageType.HYPOTHESIS,
            content=f"""
I propose the following approach to our mission:

1. First, we establish a clear testing framework
2. Then incrementally build core functionality
3. Finally, optimize and scale

This aligns with our KPIs and should be achievable within constraints.
""",
            kpi_impact={
                "metrics": list(self.mission.kpis.keys()),
                "expected_improvement": "10-15% on primary metrics"
            }
        )
        
        swarmbook.post(
            self.agent.id, self.agent.name, MessageType.HYPOTHESIS,
            proposal.content, kpi_impact=proposal.kpi_impact
        )
        
        self.proposals.append(proposal)
        self.state = "waiting_for_feedback"
        return proposal
    
    def check_votes(self, swarmbook) -> bool:
        """Check if latest proposal has enough votes"""
        if not self.proposals:
            return False
        
        latest = self.proposals[-1]
        votes = swarmbook.get_vote_count(latest.id)
        
        total_votes = votes["approve"] + votes["reject"]
        if total_votes == 0:
            return False
        
        approval_rate = votes["approve"] / total_votes
        return approval_rate >= 0.66  # 2/3 majority
    
    def execute_plan(self) -> str:
        """Execute the approved plan"""
        self.state = "executing"
        
        # In real implementation, this would:
        # 1. Write actual code
        # 2. Run tests
        # 3. Measure KPIs
        # 4. Return results
        
        return f"""
Execution Results:
- Core infrastructure: ✓ Completed
- Test coverage: 75% (target: 90%)
- KPI measurement:
  - Primary metric: +12% improvement
  - Secondary metric: +3% improvement
  
Next steps: Need additional testing to reach 90% coverage
"""
    
    def report_results(self, swarmbook, credit_system, kpi_results: dict[str, float]):
        """Report execution results to the board"""
        self.state = "reporting"
        
        content = f"""
Execution complete. KPI results:

{json.dumps(kpi_results, indent=2)}

Proposal status: SUCCESS
Credit earned: Based on KPI achievement
"""
        
        swarmbook.post(
            self.agent.id, self.agent.name, MessageType.RESULT,
            content, credit_earned=50.0  # Example credit amount
        )
    
    def consider_spawning(self, credit_system) -> Optional[dict]:
        """If enough credit accumulated, propose a new bot"""
        if credit_system.get_balance(self.agent.id) < 100:
            return None
        
        self.state = "spawning"
        
        # Generate a hypothesis for a specialized bot
        new_bot_proposal = {
            "name": "TestBot",
            "role": BotRole.TEST.value,
            "traits": {
                "optimization_strategy": "monte_carlo",  # Mutation
                "learning_rate": 0.08,  # Mutated
                "mutation_rate": 0.06,
                "risk_tolerance": "moderate",
            },
            "justification": "We need focused testing to improve coverage"
        }
        
        return new_bot_proposal
    
    def learn_and_adapt(self):
        """Update internal optimization based on results"""
        self.state = "learning"
        
        # Adaptive learning: adjust learning_rate based on recent success
        if self.agent.success_count > self.agent.failure_count:
            # Increase learning rate slightly
            self.agent.traits.learning_rate = min(
                0.3, 
                self.agent.traits.learning_rate * 1.1
            )
        else:
            # Decrease learning rate
            self.agent.traits.learning_rate = max(
                0.01,
                self.agent.traits.learning_rate * 0.9
            )
    
    def iterate(self, swarmbook, credit_system, results: Optional[dict] = None):
        """Main iteration loop"""
        self.iteration += 1
        
        # State machine progression
        if self.state == "initialized":
            self.analyze_mission()
        
        if self.state in ["analyzing", "learning"]:
            self.propose_hypothesis(swarmbook, credit_system)
        
        if self.state == "waiting_for_feedback":
            if self.check_votes(swarmbook):
                self.state = "executing"
                results = self.execute_plan()
                self.report_results(swarmbook, credit_system, results or {})
                self.agent.success_count += 1
            else:
                # Still waiting
                pass
        
        if self.state == "reporting":
            # Check if can spawn
            spawn_proposal = self.consider_spawning(credit_system)
            if spawn_proposal:
                # Post to board for vote
                self.state = "learning"
            else:
                self.state = "learning"
            
            self.learn_and_adapt()
    
    def status(self) -> str:
        """Current status"""
        return f"""
Pioneer Bot Status:
  Name: {self.agent.name}
  State: {self.state}
  Iteration: {self.iteration}
  Credit: {self.agent.traits.learning_rate}
  Success rate: {self.agent.success_count}/{self.agent.success_count + self.agent.failure_count}
"""
