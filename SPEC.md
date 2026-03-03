# SwarmBook v2 - KISS Design Specification

## Core Philosophy
- **K**eep **I**t **S**imple **S**tupid
- Markdown-defined agents (their DNA, behavior)
- More candidates than members (tournament selection)
- Simple shared governance
- Self-updating agents (never get stuck)
- Focus: Trading bot swarm

---

## Architecture

```
swarmbook/
├── agents/                    # Candidate pool (markdown files)
│   ├── pioneer.md             # Original template
│   ├── candidate-001.md       # Generated candidates
│   └── ...
├── .swarm/                    # Active swarm state
│   ├── mission.md              # What we're solving
│   ├── swarmbook.md            # Message board (markdown)
│   ├── credits.md              # Credit ledger
│   └── active/                # Currently active agents (symlinks)
│       └── candidate-001.md -> ../candidate-001.md
└── src/
    └── swarmbook/
        ├── __init__.py
        ├── agent.py            # Agent parsing & DNA
        ├── swarm.py            # Swarm orchestration
        ├── governance.py      # Simple voting
        ├── simulator.py        # Run agents in simulation
        └── cli.py              # CLI interface
```

---

## Agent DNA (Markdown Format)

```markdown
# Agent: momentum-001
## DNA
strategy: momentum
risk_tolerance: medium
position_size: 0.2
stop_loss: 0.05
take_profit: 0.10

## State
credits: 100
wins: 5
losses: 3
stuck_counter: 0
last_action: buy
created: 2026-02-27

## Behavior Rules
- IF win_rate > 0.6 THEN increase position_size by 0.05
- IF drawdown > 0.15 THEN reduce position_size by 0.1
- IF stuck_counter > 5 THEN mutate_random_dna
```

---

## Tournament Flow

1. **Spawn**: Generate N candidates from pioneer DNA (with mutations)
2. **Simulate**: Run all candidates in market simulation
3. **Rank**: After X iterations, rank by KPI (profit %)
4. **Select**: Keep top M as active swarm
5. **Repeat**: Spawn new candidates from winners, cull losers

---

## Governance (Simple)

- **Vote**: Any agent can propose (spawn/cull/mutate)
- **Threshold**: Simple majority (50% + 1)
- **Human Veto**: Always final say
- **No complex amendments** - just votes on actions

---

## Self-Update (Anti-Stuck)

- Stuck counter increments when agent repeats same action 3x
- At stuck_threshold: mutate ONE random DNA field
- Or: propose DNA change to swarmbook → vote → apply

---

## Reward (KISS)

- **KPI-based**: e.g., profit_percentage, sharpe_ratio
- **Credits**: Awarded when KPI target hit
- **Credits = Voting Power**: 1 credit = 1 vote
- **Spawn cost**: Must spend credits to create candidate

---

## First Use Case: Trading Bot Swarm

Mission: "Maximize profit while keeping drawdown < 15%"

KPIs:
- profit_percentage
- sharpe_ratio  
- max_drawdown

Agents compete in simulation, top performers stay in swarm.
