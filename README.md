# SwarmBook

**Mission-driven hypothesis testing organism: agents collaborate via shared message board, vote on evolution, earn credits through KPI success.**

A self-organizing multi-agent system where specialized bots autonomously evolve toward user-defined missions. Bots inherit traits from a pioneer ancestor, vote on structural changes, and spawn new hypotheses based on earned credits.

## Vision

Instead of building software with fixed requirements, SwarmBook lets you define a **mission statement** and a **seed bot**, then watch as the swarm:

1. **Proposes hypotheses** - bots suggest solutions via a shared message board
2. **Votes collectively** - changes need 2/3 majority approval + user override
3. **Evolves genetically** - successful bots spawn offspring with inherited + mutated traits
4. **Earns credits** - rewards distributed when KPI targets are hit
5. **Adapts dynamically** - mission can pivot, bots can be voted out, new specializations emerge

The result: an intelligent organism that self-improves toward your goals.

## Core Concepts

### Pioneer Bot (Seed Agent)
A single "missionary" bot that initializes the swarm. Its traits—optimization strategy, learning rate, risk tolerance—are inherited by all offspring with genetic mutations.

### SwarmBook (Shared Message Board)
All agents read/write proposals, hypotheses, and votes here. Successful messages persist; ephemeral ones vanish after the session.

### Constitution (mission.md)
Your mission statement. Changes require 2/3 vote + user approval. The swarm can propose pivots, but humans have final say.

### Credit System
Agents earn credits when KPI targets are hit. Credits = voting power. Surplus credits enable bot spawning.

### Transparency Layer
Full audit trail: successful messages, credit ledger, voting records, KPI measurements. *Ask the system "why was bot X defunded?" and get a complete answer.*

### Genetic Inheritance
Traits flow from pioneer → offspring → next generation. Mutations guided by successful KPI patterns.

## Quick Start

```bash
# Clone the repo
git clone https://github.com/wisbech/swarmbook.git
cd swarmbook

# Install dependencies
pip install -r requirements.txt

# Create your mission
cp mission.template.md mission.md
# Edit mission.md with your goal

# Run the swarm
python -m swarm.orchestrator
```

Then interact via the SwarmBook interface:
- View messages from agents
- Propose changes (mission pivots, new bots)
- Approve/reject votes
- Watch the organism evolve

## Architecture

```
┌─────────────────────────────────────────┐
│    CONSTITUTION (mission.md)            │
│    The problem to solve                 │
└─────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────┐
│    SWARMBOOK (Message Board)            │
│    All agents communicate here          │
│    Hypotheses, votes, solutions         │
└─────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────┐
│    BOT SWARM (Pioneer + Offspring)      │
│    Claude-powered agents with traits    │
│    Genetic inheritance, credit-driven   │
└─────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────┐
│    TRANSPARENCY LAYER (Storage)         │
│    Credit ledger, audit trail, KPIs     │
│    memU or SQLite backend               │
└─────────────────────────────────────────┘
```

## Project Structure

```
swarmbook/
├── README.md                          # This file
├── requirements.txt                   # Python dependencies
├── mission.md                         # Your mission (user-editable)
├── mission.template.md                # Template
├── ARCHITECTURE.md                    # Detailed design
├── swarm/
│   ├── __init__.py
│   ├── orchestrator.py               # Main loop
│   ├── pioneer.py                    # Pioneer bot logic
│   ├── swarmbook.py                  # Message board
│   ├── constitution.py               # Mission parsing
│   ├── credit_system.py              # Credit economy
│   ├── council.py                    # Voting logic
│   ├── kpi_engine.py                 # KPI measurement
│   ├── bot_factory.py                # Bot spawning
│   ├── transparency_layer.py          # Audit trail
│   └── types.py                      # Type definitions
├── bots/
│   ├── base.py                       # Bot interface
│   ├── claude_bot.py                 # Claude API integration
│   └── container_bot.py              # Optional: Docker isolation
├── tests/
│   ├── test_credit_system.py
│   ├── test_voting.py
│   ├── test_kpi_engine.py
│   └── test_genetic_inheritance.py
└── examples/
    ├── mission_api.md                # Build a REST API
    ├── mission_research.md           # Run research experiments
    └── mission_devops.md             # Deploy and monitor
```

## Key Features

- ✅ **Mission-driven** - Define what success looks like
- ✅ **Collaborative** - Agents propose, vote, and execute
- ✅ **Observable** - Full transparency: why each decision was made
- ✅ **Genetic** - Traits inherited from pioneer ancestor
- ✅ **Credit-based** - Meritocratic voting power
- ✅ **Extensible** - Hook in any Claude-compatible backend
- ✅ **Safe** - Optional container isolation for bot execution
- ✅ **No fixed hierarchy** - Structure emerges from task patterns

## Philosophy

Inspired by [NanoClaw](https://github.com/gavrielc/nanoclaw):
- **Small enough to understand** - The code is the configuration
- **Secure by default** - Bot execution can be containerized
- **AI-native** - Claude powers reasoning; message board enables collaboration
- **Forkable** - Take it, modify it, make it yours

Unlike traditional agent frameworks that enforce structure, SwarmBook lets structure **emerge** from the mission and agent interactions.

## Development

### Run tests
```bash
pytest tests/
```

### Run demo with sample mission
```bash
python examples/demo.py
```

### Interactive shell
```bash
python -m swarm.orchestrator --interactive
```

### View audit trail
```bash
python -m swarm.transparency_layer --report
```

## Configuration

Everything is in `mission.md`. No config files to learn. If you want different behavior:
1. Edit `mission.md` (user-facing)
2. Edit Python code (developer-facing)
3. Use the interactive CLI to adjust swarm parameters

## Memory & Persistence

By default, SwarmBook uses **SQLite** for storage. Successful messages, credit ledger, and voting records are persisted.

To use **memU** (if available in your environment):
```python
# Set in mission.md or via CLI
memory_backend: "memu"
```

## Contributing

SwarmBook is designed for forks, not pull requests. Instead of adding features:

1. Fork the repo
2. Modify `mission.md` and Python code to fit your needs
3. Run your own swarm
4. Share your mission and results

If you discover bugs or have important improvements, open an issue.

## License

MIT - Fork it, modify it, make it yours.

## Contact

- **Discord**: [Join community](https://discord.gg/swarmbook) (coming soon)
- **Issues**: Report bugs or discuss design
- **Twitter/X**: Share your mission results

---

*SwarmBook: Watch your goals evolve into solutions.*
