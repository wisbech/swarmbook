"""Demo: Run a simple swarm mission"""

from swarm.types import Mission, Agent, BotRole, BotTraits
from swarm.orchestrator import SwarmOrchestrator
from swarm.mission import parse_mission_from_file


def demo_simple_mission():
    """Run a simple demo with a basic mission"""
    
    # Define a simple mission
    mission = Mission(
        objective="Build a simple Python CLI tool for file processing",
        kpis={
            "code_quality": 0.85,
            "test_coverage": 0.90,
            "documentation_completeness": 0.95
        },
        constraints=[
            "Must be Python 3.12+",
            "Single file implementation preferred",
            "Include help text"
        ],
        background="We need a robust tool for processing CSV files"
    )
    
    # Create orchestrator
    orchestrator = SwarmOrchestrator(mission)
    
    # Initialize pioneer
    pioneer = orchestrator.initialize_pioneer()
    print(f"Pioneer initialized: {pioneer.agent.name}")
    print(f"Starting credit: {orchestrator.credit_system.get_balance(pioneer.agent.id)}\n")
    
    # Run 20 iterations
    for i in range(20):
        print(f"\n--- Iteration {i+1} ---")
        orchestrator.run_iteration()
        
        # Print status
        print(f"Pioneer state: {pioneer.state}")
        print(f"Messages on board: {len(orchestrator.swarmbook.messages)}")
        print(f"Archived: {len(orchestrator.swarmbook.archived_messages)}")
        
        if pioneer.proposals:
            latest = pioneer.proposals[-1]
            votes = orchestrator.swarmbook.get_vote_count(latest.id)
            print(f"Latest proposal votes: approve={votes['approve']}, reject={votes['reject']}")
        
        # Demo: Simulate some votes
        if pioneer.proposals and i % 3 == 0:
            msg = pioneer.proposals[-1]
            orchestrator.swarmbook.add_vote(msg.id, f"agent-sim-{i}", "approve")
            if i % 5 == 0:
                orchestrator.swarmbook.add_vote(msg.id, f"agent-sim-{i+1}", "approve")
    
    # Final report
    orchestrator.print_final_report()


if __name__ == "__main__":
    demo_simple_mission()
