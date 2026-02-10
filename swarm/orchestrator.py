"""Orchestrator - main loop that runs the swarm"""

from datetime import datetime
from swarm.types import Agent, BotRole, BotTraits, Mission
from swarm.swarmbook import SwarmBook
from swarm.credit_system import CreditSystem
from swarm.pioneer import PioneerBot


class SwarmOrchestrator:
    """Main orchestrator for the swarm"""
    
    def __init__(self, mission: Mission):
        self.mission = mission
        self.swarmbook = SwarmBook()
        self.credit_system = CreditSystem()
        self.agents: dict[str, Agent] = {}
        self.pioneer: Optional[PioneerBot] = None
        self.iteration = 0
        self.max_iterations = 100
        self.running = False
    
    def initialize_pioneer(self) -> PioneerBot:
        """Create the pioneer bot"""
        import uuid
        
        agent = Agent(
            id=f"pioneer-{uuid.uuid4().hex[:6]}",
            name="Missionary Agent",
            role=BotRole.PIONEER,
            traits=BotTraits(
                optimization_strategy="gradient_descent",
                learning_rate=0.1,
                mutation_rate=0.05,
                risk_tolerance="moderate",
                specialization=BotRole.PIONEER
            ),
            credit=50.0  # Starting credit
        )
        
        self.agents[agent.id] = agent
        self.credit_system.create_account(agent.id, agent.credit)
        
        pioneer = PioneerBot(agent, self.mission)
        self.pioneer = pioneer
        
        return pioneer
    
    def spawn_bot(self, parent_id: str, name: str, role: BotRole, 
                  traits: BotTraits) -> Agent:
        """Spawn a new bot from an existing bot's proposal"""
        import uuid
        
        agent = Agent(
            id=f"bot-{uuid.uuid4().hex[:6]}",
            name=name,
            role=role,
            traits=traits,
            parent_id=parent_id,
            credit=0.0  # New bots start with 0 credit
        )
        
        self.agents[agent.id] = agent
        self.credit_system.create_account(agent.id, 0.0)
        
        # Charge parent bot for spawning
        self.credit_system.spend_credit(parent_id, 50.0, "spawn_new_bot")
        
        return agent
    
    def run_iteration(self):
        """Run one iteration of the swarm"""
        self.iteration += 1
        
        if not self.pioneer:
            self.initialize_pioneer()
        
        # Step 1: Pioneer proposes
        self.pioneer.iterate(self.swarmbook, self.credit_system)
        
        # Step 2: (Placeholder) Other bots would act here
        
        # Step 3: Process votes (simplified)
        # In real implementation: tally votes, make decisions
        
        # Step 4: Archive successful messages
        for msg in self.swarmbook.messages[:]:
            if msg.status == "approved":
                self.swarmbook.archive_successful(msg.id)
    
    def run(self, max_iterations: int = 100):
        """Run the swarm orchestrator"""
        self.running = True
        self.max_iterations = max_iterations
        
        print(f"Starting SwarmBook Orchestrator")
        print(f"Mission: {self.mission.objective}")
        print(f"Max iterations: {max_iterations}\n")
        
        while self.running and self.iteration < max_iterations:
            self.run_iteration()
            
            if self.iteration % 10 == 0:
                print(f"Iteration {self.iteration}")
                print(self.swarmbook.summary())
                print(self.credit_system.summary())
        
        self.print_final_report()
    
    def stop(self):
        """Stop the orchestrator"""
        self.running = False
    
    def print_final_report(self):
        """Print final status report"""
        print("\n" + "="*60)
        print("FINAL SWARMBOOK REPORT")
        print("="*60)
        
        print(f"\nMission: {self.mission.objective}")
        print(f"Total iterations: {self.iteration}")
        print(f"Total agents spawned: {len(self.agents)}")
        
        print("\nAgent Status:")
        for agent in self.agents.values():
            print(f"  {agent.name} ({agent.role.value}): "
                  f"credit={self.credit_system.get_balance(agent.id):.2f}, "
                  f"success={agent.success_count}, failures={agent.failure_count}")
        
        print(f"\nSwarmBook Size: {len(self.swarmbook)} messages")
        print(f"Archived (successful): {len(self.swarmbook.archived_messages)}")
        
        print("\n" + self.credit_system.audit_trail())
    
    def status(self) -> str:
        """Current system status"""
        return f"""
SwarmBook Status:
  Iteration: {self.iteration}
  Agents: {len(self.agents)}
  Messages: {len(self.swarmbook)}
  Pioneer state: {self.pioneer.state if self.pioneer else 'None'}
"""


# Type hint fix
from typing import Optional
