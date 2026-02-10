"""Demo: SwarmBook with Claude Reasoning"""

import os
from swarm.types import Mission, Agent, BotRole, BotTraits
from swarm.orchestrator import SwarmOrchestrator
from swarm.pioneer_claude import PioneerBotWithClaude
from swarm.swarmbook import SwarmBook
from swarm.credit_system import CreditSystem


def demo_with_claude_reasoning():
    """Run SwarmBook with real Claude reasoning"""
    
    # Check for API key
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("⚠️  ANTHROPIC_API_KEY not set.")
        print("Set it with: export ANTHROPIC_API_KEY='sk-...'")
        return
    
    print("="*60)
    print("SwarmBook with Claude Reasoning")
    print("="*60)
    
    # Define mission
    mission = Mission(
        objective="Build a Python CLI tool to process CSV files with data validation",
        kpis={
            "test_coverage": 0.90,
            "latency_ms": 500,
            "documentation": 0.95,
            "code_quality": 0.85
        },
        constraints=[
            "Must be Python 3.12+",
            "No external CSV libraries (use stdlib)",
            "Single file preferred",
            "Comprehensive error handling"
        ],
        background="Our users need a reliable tool they can trust with data"
    )
    
    print(f"\n📋 Mission: {mission.objective}\n")
    print(f"KPI Targets: {mission.kpis}\n")
    
    # Initialize swarm components
    swarmbook = SwarmBook()
    credit_system = CreditSystem()
    
    # Create pioneer bot
    import uuid
    pioneer_agent = Agent(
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
        credit=100.0
    )
    
    credit_system.create_account(pioneer_agent.id, pioneer_agent.credit)
    
    # Initialize pioneer with Claude
    use_extended_thinking = input(
        "\nUse extended thinking for deeper analysis? (y/n): "
    ).lower() == 'y'
    
    pioneer = PioneerBotWithClaude(
        pioneer_agent, 
        mission,
        use_extended_thinking=use_extended_thinking
    )
    
    print(f"\n✨ {pioneer.agent.name} initialized with Claude reasoning\n")
    
    # Run iterations
    iterations = int(input("How many iterations to run? (1-10): ") or "3")
    iterations = max(1, min(10, iterations))
    
    for i in range(iterations):
        print(f"\n{'='*60}")
        print(f"ITERATION {i+1}")
        print(f"{'='*60}")
        
        try:
            pioneer.iterate(swarmbook, credit_system)
            
            # Simulate some votes if we have a proposal
            if pioneer.proposals:
                latest = pioneer.proposals[-1]
                if latest.id not in [m.id for m in swarmbook.archived_messages]:
                    swarmbook.add_vote(latest.id, f"agent-sim-{i}", "approve")
                    if i > 0:
                        swarmbook.add_vote(latest.id, f"agent-sim-{i+1}", "approve")
            
            print(f"\n{pioneer.status()}")
            print(f"SwarmBook messages: {len(swarmbook.messages)}")
            print(f"Credit balance: {credit_system.get_balance(pioneer.agent.id):.2f}")
            
        except Exception as e:
            print(f"\n❌ Error in iteration {i+1}: {e}")
            import traceback
            traceback.print_exc()
            break
    
    # Final report
    print(f"\n{'='*60}")
    print("FINAL REPORT")
    print(f"{'='*60}")
    print(f"\nTotal iterations: {pioneer.iteration}")
    print(f"Success rate: {pioneer.agent.success_count} successes, "
          f"{pioneer.agent.failure_count} failures")
    print(f"Final credit balance: {credit_system.get_balance(pioneer.agent.id):.2f}")
    print(f"Messages on board: {len(swarmbook.messages)}")
    print(f"Archived messages: {len(swarmbook.archived_messages)}")
    
    # Show conversation history
    print("\n" + "="*60)
    print("CONVERSATION HISTORY WITH CLAUDE")
    print("="*60)
    
    history = pioneer.reasoner.get_conversation()
    print(f"\nTotal turns: {len(history)}")
    
    if input("\nShow conversation? (y/n): ").lower() == 'y':
        for i, msg in enumerate(history):
            role = "USER" if msg["role"] == "user" else "CLAUDE"
            content = msg["content"][:200] + "..." if len(msg["content"]) > 200 else msg["content"]
            print(f"\n[{i+1}] {role}:")
            print(f"    {content}")


if __name__ == "__main__":
    demo_with_claude_reasoning()
