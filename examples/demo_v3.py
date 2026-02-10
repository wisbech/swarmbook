#!/usr/bin/env python3
"""
SwarmBook v3 Full-Stack Demo
Demonstrates: Persistence, Governance, Decisions, Container Execution

This demo shows:
1. Agents persisting state to memU
2. Constitutional amendments with voting
3. Conflict resolution via decision coordinator
4. A2A market transactions
5. Container-based code execution
6. KPI measurement and credit rewards
"""

import asyncio
from datetime import datetime

from swarm.types import Mission, Agent, Message
from swarm.credit_system import CreditLedger
from swarm.swarmbook import SwarmBook
from swarm.persistence import MemoryStore
from swarm.persistence.memu_backend import MemUBackend
from swarm.governance import GovernanceEngine, Amendment
from swarm.decisions import DecisionCoordinator, Conflict
from swarm.execution import DockerExecutionBackend
from swarm.orchestrator_v3 import OrchestratorV3


async def user_approval_callback(amendment: Amendment) -> bool:
    """
    User approval for constitutional amendments
    
    In production, this would be:
    - CLI prompt
    - HTTP endpoint
    - Vote via smart contract
    """
    print(f"\n🗳️  AMENDMENT VOTING: {amendment.description}")
    print(f"   Approve: {amendment.votes_approve} | Reject: {amendment.votes_reject}")
    
    # Simulate user approval
    # In real system, wait for user input
    return amendment.votes_approve > amendment.votes_reject


async def demo_v3():
    """Run full v3 demo"""
    
    print("=" * 70)
    print("🧬 SwarmBook v3 - Full Stack Demo")
    print("=" * 70)
    
    # ========== Setup Mission ==========
    mission = Mission(
        name="Optimize Trading Strategy",
        description="Find optimal parameters for automated trading",
        kpis=["profit_percentage", "win_rate", "sharpe_ratio"],
        success_threshold=0.80
    )
    print(f"\n📋 Mission: {mission.name}")
    print(f"   KPIs: {', '.join(mission.kpis)}")
    
    # ========== Initialize Persistence Layer ==========
    print("\n💾 Initializing Persistence Layer...")
    persistence = MemoryStore(
        backend=MemUBackend(data_dir=".memu")
    )
    await persistence.backend.initialize()
    print("   ✓ memU backend initialized at .memu/")
    
    # ========== Initialize Governance Layer ==========
    print("\n🗳️  Initializing Governance Layer...")
    governance = GovernanceEngine(mission=mission)
    print("   ✓ Constitution created from mission")
    print(f"   ✓ Governance model: 2/3 council vote + benevolent monarch approval")
    
    # ========== Initialize Decision Coordinator ==========
    print("\n⚖️  Initializing Decision Coordinator...")
    decision_coordinator = DecisionCoordinator()
    print("   ✓ Decision coordinator ready")
    print("   ✓ Can handle: voting, conflicts, A2A market, swarm splits")
    
    # ========== Initialize Execution Backend ==========
    print("\n🐳 Initializing Execution Backend...")
    execution_backend = DockerExecutionBackend(
        image="python:3.12-slim",
        max_containers=5
    )
    print("   ✓ Docker execution backend ready (or set to mock mode)")
    print("   ✓ Will execute agent code in isolated containers")
    
    # ========== Initialize Orchestrator v3 ==========
    print("\n🎭 Initializing OrchestratorV3...")
    orchestrator = OrchestratorV3(
        mission=mission,
        persistence=persistence,
        governance=governance,
        decision_coordinator=decision_coordinator,
        execution_backend=execution_backend,
        user_approval_callback=user_approval_callback
    )
    await orchestrator.initialize()
    print("   ✓ OrchestratorV3 initialized")
    
    # ========== Create Initial Agents ==========
    print("\n🤖 Creating Initial Pioneer Swarm...")
    
    agents = {
        "pioneer-001": Agent(
            id="pioneer-001",
            name="Strategy Optimizer Alpha",
            role="strategy_optimizer",
            credits=100.0,
            status="active",
            code="# Optimize trading parameters\nresults = {'profit_percentage': 12.5}"
        ),
        "pioneer-002": Agent(
            id="pioneer-002",
            name="Risk Analyzer Beta",
            role="risk_analyzer",
            credits=80.0,
            status="active",
            code="# Analyze risk metrics\nresults = {'sharpe_ratio': 1.8}"
        ),
        "pioneer-003": Agent(
            id="pioneer-003",
            name="Market Observer Gamma",
            role="market_observer",
            credits=60.0,
            status="active",
            code="# Observe market conditions\nresults = {'win_rate': 0.65}"
        ),
    }
    
    orchestrator.agents = agents
    
    for agent_id, agent in agents.items():
        print(f"   ✓ {agent.name} ({agent_id})")
        print(f"     - Role: {agent.role}, Credits: {agent.credits}")
    
    # ========== Propose Amendment ==========
    print("\n📜 Proposing Constitutional Amendment...")
    
    amendment = Amendment(
        id="amend-001",
        description="Increase bot spawn threshold from 100 to 150 credits",
        votes_approve=2,  # 2 agents approve
        votes_reject=1,   # 1 agent rejects
        status="pending"
    )
    
    governance.constitution.amendments.append(amendment)
    print(f"   ✓ Amendment proposed: {amendment.description}")
    print(f"   ✓ Initial votes: {amendment.votes_approve} approve, {amendment.votes_reject} reject")
    print(f"   ✓ 2/3 threshold: {amendment.votes_approve / (amendment.votes_approve + amendment.votes_reject) >= 0.66}")
    
    # ========== Simulate Conflict ==========
    print("\n⚔️  Simulating Agent Conflict...")
    
    conflict = Conflict(
        id="conflict-001",
        description="Disagreement on strategy direction: aggressive vs conservative",
        parties=["pioneer-001", "pioneer-002"],
        proposals=["aggressive-strategy", "conservative-strategy"]
    )
    
    print(f"   ✓ Conflict created: {conflict.description}")
    print(f"   ✓ Parties: {', '.join(conflict.parties)}")
    print(f"   ✓ Resolution type: {conflict.resolution_type} (voting)")
    
    # ========== Run Swarm Steps ==========
    print("\n▶️  Running Swarm Iterations...")
    
    for iteration in range(3):
        print(f"\n--- Iteration {iteration + 1} ---")
        
        state = await orchestrator.step()
        
        print(f"   Timestamp: {state.timestamp.isoformat()}")
        print(f"   Agents: {state.agent_count} | Credits: {state.total_credits:.0f}")
        print(f"   Decisions: {state.decision_count} | Amendments: {state.constitution_version}")
        print(f"   memU Keys: {len(state.memU_keys)}")
    
    # ========== Demonstrate A2A Market ==========
    print("\n💱 Demonstrating A2A Market Transaction...")
    
    success = await decision_coordinator.market_transaction(
        from_agent_id="pioneer-001",
        to_agent_id="pioneer-002",
        credits=20.0,
        service="strategy_review",
        credit_system=None  # Would pass in real system
    )
    
    print(f"   ✓ Market transaction: pioneer-001 → pioneer-002")
    print(f"   ✓ Service: strategy_review")
    print(f"   ✓ Credits: 20.0")
    print(f"   ✓ Status: {'completed' if success else 'failed'}")
    
    # ========== Show Final Statistics ==========
    print("\n📊 Final Swarm Statistics")
    print("-" * 70)
    
    stats = orchestrator.get_stats()
    for key, value in stats.items():
        key_display = key.replace("_", " ").title()
        print(f"   {key_display}: {value}")
    
    # ========== Show Persistence Data ==========
    print("\n💾 Persisted Data (memU)")
    print("-" * 70)
    
    state = orchestrator.state_history[-1] if orchestrator.state_history else None
    if state:
        print(f"   Keys persisted to memU: {len(state.memU_keys)}")
        for i, key in enumerate(state.memU_keys[:5], 1):
            print(f"     {i}. {key}")
        if len(state.memU_keys) > 5:
            print(f"     ... and {len(state.memU_keys) - 5} more")
    
    # ========== Show Governance Status ==========
    print("\n🗳️  Governance Status")
    print("-" * 70)
    
    print(f"   Constitution version: {len(governance.constitution.amendments)}")
    for amendment in governance.constitution.amendments:
        status_emoji = "✓" if amendment.status == "approved" else "✗" if amendment.status == "rejected" else "⏳"
        print(f"   {status_emoji} {amendment.description}")
        print(f"      Status: {amendment.status} | Votes: {amendment.votes_approve}✓ {amendment.votes_reject}✗")
    
    # ========== Show Decision History ==========
    print("\n⚖️  Decision History")
    print("-" * 70)
    
    print(f"   Total decisions: {len(decision_coordinator.decisions)}")
    print(f"   Active conflicts: {len(await decision_coordinator.get_active_conflicts())}")
    print(f"   Market transactions: {len(decision_coordinator.market_ledger)}")
    
    for transaction in decision_coordinator.market_ledger:
        print(f"   ✓ {transaction['from']} → {transaction['to']}: {transaction['credits']} credits")
    
    print("\n" + "=" * 70)
    print("✅ Demo complete!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(demo_v3())
