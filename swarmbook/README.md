# SwarmBook v2 - KISS Self-Evolving Agent Swarm

**Self-evolving agent swarm with markdown-defined agents, tournament selection, and simple governance.**

## Philosophy

- **K**eep **I**t **S**imple **S**tupid
- Markdown-defined agents (their DNA, behavior)
- More candidates than members (tournament selection)
- Simple shared governance
- Self-updating agents (never get stuck)
- Focus: Trading bot swarm

## Quick Start

```bash
# Install
cd swarmbook
pip install -e .

# Initialize a new trading swarm
swarmbook init "Maximize trading profits"

# Run a full tournament (5 generations, 8 candidates each)
swarmbook tournament -g 5 -c 8

# Or step by step:
swarmbook spawn -c 8      # Spawn 8 candidates
swarmbook simulate -s 150 # Run simulation (150 steps)
swarmbook evolve         # Select best as new swarm

# Check status
swarmbook status
```

## Architecture

```
.swarm/
├── mission.md           # What we're solving
├── swarmbook.md         # Full state
├── governance.json       # Proposals & votes
├── credits.json         # Credit ledger
└── agents/
    ├── pioneer.md       # Original agent template
    └── candidate-*.md   # Generated agents (each is markdown)
```

## Agent DNA (Markdown Format)

Agents are defined in simple markdown files:

```markdown
# Agent: momentum-001
## DNA
strategy: momentum
risk_tolerance: medium
position_size: 0.15
stop_loss: 0.05
take_profit: 0.10
entry_lookback: 20

## State
credits: 100
wins: 5
losses: 3
stuck_counter: 0

## Status
active: true
```

## Tournament Flow

1. **Spawn**: Generate N candidates from pioneer (with random mutations)
2. **Simulate**: Run all candidates in market simulation
3. **Rank**: Rank by performance (profit %, sharpe ratio)
4. **Select**: Keep top M as active swarm
5. **Repeat**: Spawn new candidates from winners each generation

## Governance (Simple)

- **Proposals**: Any agent can propose spawn/cull/mutate
- **Voting**: Simple majority (50% + 1)
- **Human Veto**: Always final say
- **Credits = Votes**: More credits = more voting power

## Commands

| Command | Description |
|---------|-------------|
| `init MISSION` | Create new swarm |
| `status` | Show swarm state |
| `spawn -c N` | Spawn N candidates |
| `simulate -s N` | Run N simulation steps |
| `evolve` | Select best agents |
| `propose TYPE --target AGENT` | Create proposal |
| `vote ID AGENT YES/NO` | Vote on proposal |
| `tournament -g G -c C -s S` | Run full tournament |
| `market` | Show market chart |

## Trading Swarm Example

```bash
# Create trading swarm
swarmbook init "Maximize profit, keep drawdown < 15%"

# Run tournament
swarmbook tournament -g 10 -c 10 -s 200

# Check best agent
swarmbook status
```

The swarm will evolve trading strategies automatically through tournament selection. The best performers (highest profit, best sharpe) stay in the swarm.

## Key Features

- **Markdown Agents**: Each agent is a simple `.md` file - easy to read, edit, version control
- **DNA Mutation**: Offspring inherit + mutate traits from parents
- **Tournament Selection**: More candidates than slots - only fittest survive
- **Credit Economy**: Agents earn credits for performance = voting power
- **Self-Healing**: Stuck agents auto-mutate to escape local optima

## Files

```
swarmbook/
├── src/swarmbook/
│   ├── __init__.py       # Package
│   ├── agent.py          # Agent DNA & state
│   ├── swarm.py          # Swarm orchestration
│   ├── governance.py    # Simple voting
│   ├── simulator.py     # Trading simulation
│   └── cli.py           # CLI interface
├── pyproject.toml
└── README.md
```
