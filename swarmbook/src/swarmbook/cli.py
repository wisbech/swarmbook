"""
CLI - Command line interface for SwarmBook
"""
import asyncio
import argparse
from pathlib import Path
import sys
import random

from swarmbook.agent import Agent, create_pioneer
from swarmbook.swarm import Swarm, Mission
from swarmbook.simulator import run_tournament, SimulatedMarket, CREDIT_CONVERSION_FACTOR


def cmd_init(args):
    """Initialize a new swarm"""
    swarm_dir = Path(args.directory)
    swarm_dir.mkdir(parents=True, exist_ok=True)
    
    # Create pioneer
    pioneer = create_pioneer("pioneer")
    
    # Create mission
    mission = Mission(
        objective=args.mission,
        kpis={
            'profit_percentage': 0.10,
            'sharpe_ratio': 1.5,
            'max_drawdown': 0.15
        }
    )
    
    # Create swarm
    swarm = Swarm(mission=mission)
    swarm.initialize(pioneer)
    swarm.save(swarm_dir)
    
    print(f"✅ Initialized swarm at {swarm_dir}")
    print(f"   Pioneer: {pioneer.name}")
    print(f"   Mission: {mission.objective}")


def cmd_status(args):
    """Show swarm status"""
    swarm_dir = Path(args.directory)
    
    if not (swarm_dir / "mission.md").exists():
        print("❌ No swarm found. Run 'swarmbook init' first.")
        return
    
    swarm = Swarm.load(swarm_dir)
    
    print(f"\n🧬 Swarm Status")
    print(f"   Generation: {swarm.generation}")
    print(f"   Active: {len(swarm.active)} / {swarm.max_active}")
    print(f"   Candidates: {len(swarm.candidates)} / {swarm.max_candidates}")
    print(f"\n📊 Active Agents:")
    
    for name, agent in swarm.active.items():
        print(f"   • {name}")
        print(f"     Strategy: {agent.dna.strategy}, Risk: {agent.dna.risk_tolerance}")
        print(f"     Credits: {agent.state.credits:.1f}, Win rate: {agent.win_rate:.1%}")
    
    print(f"\n💰 Credits:")
    for agent, bal in sorted(swarm.credits.balances.items(), key=lambda x: -x[1])[:5]:
        print(f"   • {agent}: {bal:.1f}")


def cmd_spawn(args):
    """Spawn new candidates"""
    swarm_dir = Path(args.directory)
    swarm = Swarm.load(swarm_dir)
    
    # Spawn from best agent or specified
    source = args.from_agent or list(swarm.active.keys())[0]
    count = args.count
    
    new_agents = swarm.spawn_candidates(source, count)
    swarm.save(swarm_dir)
    
    print(f"✅ Spawned {len(new_agents)} candidates from {source}")
    for a in new_agents:
        print(f"   • {a.name}")


def cmd_simulate(args):
    """Run simulation tournament"""
    swarm_dir = Path(args.directory)
    swarm = Swarm.load(swarm_dir)
    
    steps = args.steps
    
    print(f"\n🎮 Running simulation ({steps} steps)...")
    print("-" * 50)
    
    results = run_tournament(swarm, steps)
    
    print("\n📊 Results:")
    for i, (agent, result) in enumerate(results, 1):
        print(f"\n{i}. {agent.name}")
        print(f"   Return: {result['total_return']:+.1%}")
        print(f"   Drawdown: {result['max_drawdown']:.1%}")
        print(f"   Sharpe: {result['sharpe_ratio']:.2f}")
        print(f"   Win rate: {result['win_rate']:.1%}")
        print(f"   Trades: {result['trades']}")
        
        # Award credits based on performance
        credits_earned = result['total_return'] * CREDIT_CONVERSION_FACTOR
        swarm.credits.award(agent.name, credits_earned, f"simulation reward")
    
    # Update rankings
    swarm.generation += 1
    swarm.save(swarm_dir)
    
    print(f"\n✅ Generation {swarm.generation} complete")
    print(f"   Total credits in swarm: {sum(swarm.credits.balances.values()):.1f}")


def cmd_evolve(args):
    """Evolve: select best agents as new swarm"""
    swarm_dir = Path(args.directory)
    swarm = Swarm.load(swarm_dir)
    
    # Get rankings
    rankings = swarm.get_rankings()
    
    print("\n🧬 Current Rankings:")
    for i, (name, fitness) in enumerate(rankings[:10], 1):
        agent = swarm.candidates[name]
        print(f"   {i}. {name}: fitness={fitness:.1f}, credits={agent.state.credits:.1f}, win_rate={agent.win_rate:.1%}")
    
    # Select new active
    swarm.select_active(rankings)
    swarm.generation += 1
    swarm.save(swarm_dir)
    
    print(f"\n✅ Evolved to generation {swarm.generation}")
    print(f"   Active: {list(swarm.active.keys())}")


def cmd_propose(args):
    """Create a proposal"""
    swarm_dir = Path(args.directory)
    swarm = Swarm.load(swarm_dir)
    
    if args.type == "spawn":
        from_agent = args.target or list(swarm.active.keys())[0]
        pid = swarm.propose_spawn("cli-user", from_agent, 1)
    elif args.type == "cull":
        pid = swarm.propose_cull("cli-user", args.target)
    elif args.type == "mutate":
        pid = swarm.propose_mutate("cli-user", args.target)
    else:
        print("Unknown proposal type")
        return
    
    swarm.save(swarm_dir)
    print(f"✅ Created proposal: {pid}")


def cmd_vote(args):
    """Vote on proposal"""
    swarm_dir = Path(args.directory)
    swarm = Swarm.load(swarm_dir)
    
    swarm.governance.vote(args.proposal, args.agent, args.decision)
    swarm.save(swarm_dir)
    
    print(f"✅ Voted {args.decision} on {args.proposal}")


def cmd_tournament(args):
    """Run full tournament: spawn many, simulate, evolve"""
    swarm_dir = Path(args.directory)
    swarm = Swarm.load(swarm_dir)
    
    generations = args.generations
    candidates_per_gen = args.candidates
    
    print(f"🏆 Running {generations}-generation tournament")
    print("=" * 50)
    
    for gen in range(generations):
        print(f"\n--- Generation {gen + 1} ---")
        
        # Spawn new candidates
        best = max(swarm.active.values(), key=lambda a: a.state.credits)
        new_agents = swarm.spawn_candidates(best.name, candidates_per_gen)
        print(f"Spawned {len(new_agents)} candidates")
        
        # Simulate all
        results = run_tournament(swarm, args.steps)
        
        # Award credits
        for agent, result in results:
            credits_earned = result['total_return'] * CREDIT_CONVERSION_FACTOR
            swarm.credits.award(agent.name, credits_earned, "tournament")
        
        # Rank and select
        rankings = swarm.get_rankings()
        swarm.select_active(rankings)
        
        print(f"Top performer: {results[0][0].name} ({results[0][1]['total_return']:+.1%})")
        print(f"Active swarm: {list(swarm.active.keys())}")
    
    swarm.save(swarm_dir)
    
    print("\n" + "=" * 50)
    print("🏆 Tournament complete!")
    print(f"   Final generation: {swarm.generation}")
    print(f"   Best agent: {list(swarm.active.values())[0].name}")


def cmd_market(args):
    """Show simulated market chart"""
    market = SimulatedMarket(trend=0.0005)
    
    for _ in range(args.steps):
        market.step()
    
    # Simple ASCII chart
    prices = market.history[-50:]
    min_p = min(prices)
    max_p = max(prices)
    range_p = max_p - min_p
    
    print("\n📈 Market (last 50 steps)")
    print("-" * 40)
    
    for p in prices:
        bars = int((p - min_p) / range_p * 30) if range_p > 0 else 15
        print("█" * bars + f" {p:.2f}")


def main():
    parser = argparse.ArgumentParser(description="SwarmBook - Self-evolving agent swarm")
    parser.add_argument('-d', '--directory', default='.swarm', help='Swarm directory')
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # init
    p_init = subparsers.add_parser('init', help='Initialize new swarm')
    p_init.add_argument('mission', nargs='?', default='Maximize trading profits')
    p_init.set_defaults(func=cmd_init)
    
    # status
    p_status = subparsers.add_parser('status', help='Show swarm status')
    p_status.set_defaults(func=cmd_status)
    
    # spawn
    p_spawn = subparsers.add_parser('spawn', help='Spawn new candidates')
    p_spawn.add_argument('--from', dest='from_agent', help='Source agent')
    p_spawn.add_argument('-c', '--count', type=int, default=3, help='Number to spawn')
    p_spawn.set_defaults(func=cmd_spawn)
    
    # simulate
    p_sim = subparsers.add_parser('simulate', help='Run simulation')
    p_sim.add_argument('-s', '--steps', type=int, default=100, help='Steps per agent')
    p_sim.set_defaults(func=cmd_simulate)
    
    # evolve
    p_evolve = subparsers.add_parser('evolve', help='Evolve swarm (select best)')
    p_evolve.set_defaults(func=cmd_evolve)
    
    # propose
    p_prop = subparsers.add_parser('propose', help='Create proposal')
    p_prop.add_argument('type', choices=['spawn', 'cull', 'mutate'])
    p_prop.add_argument('--target', help='Target agent')
    p_prop.set_defaults(func=cmd_propose)
    
    # vote
    p_vote = subparsers.add_parser('vote', help='Vote on proposal')
    p_vote.add_argument('proposal', help='Proposal ID')
    p_vote.add_argument('agent', help='Voting agent')
    p_vote.add_argument('decision', choices=['yes', 'no'])
    p_vote.set_defaults(func=cmd_vote)
    
    # tournament
    p_tourney = subparsers.add_parser('tournament', help='Run full tournament')
    p_tourney.add_argument('-g', '--generations', type=int, default=5, help='Generations')
    p_tourney.add_argument('-c', '--candidates', type=int, default=5, help='Candidates per gen')
    p_tourney.add_argument('-s', '--steps', type=int, default=100, help='Steps per sim')
    p_tourney.set_defaults(func=cmd_tournament)
    
    # market
    p_market = subparsers.add_parser('market', help='Show market chart')
    p_market.add_argument('-s', '--steps', type=int, default=50, help='Steps')
    p_market.set_defaults(func=cmd_market)
    
    args = parser.parse_args()
    
    if args.command is None:
        parser.print_help()
        return
    
    args.func(args)


if __name__ == "__main__":
    main()
