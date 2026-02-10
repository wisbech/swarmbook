# Getting Started with SwarmBook + Claude

## Quick Start (5 minutes)

### 1. Install Dependencies
```bash
cd /Users/wrill/Documents/Codiac/Agents/swarmbook
uv pip install -r requirements.txt
```

### 2. Set API Key
```bash
export ANTHROPIC_API_KEY="sk-..."  # Your Anthropic API key
```

### 3. Run Demo with Claude
```bash
python examples/demo_claude.py
```

You'll be asked:
- **Use extended thinking?** → Start with `n` (fast), then try `y` (deep analysis)
- **How many iterations?** → Try `3` to see the swarm evolve
- **Show conversation?** → `y` to see Claude's reasoning

### 4. Create Your Mission
```bash
cp mission.template.md mission.md
nano mission.md  # Edit with your objective
```

Then run with your mission:
```bash
python -c "
from swarm.types import Mission
from swarm.mission import parse_mission_from_file
from swarm.orchestrator import SwarmOrchestrator
from swarm.pioneer_claude import PioneerBotWithClaude
from swarm.swarmbook import SwarmBook
from swarm.credit_system import CreditSystem
import uuid
from swarm.types import Agent, BotRole, BotTraits

mission = parse_mission_from_file('mission.md')
swarmbook = SwarmBook()
credit_system = CreditSystem()

agent = Agent(
    id=f'pioneer-{uuid.uuid4().hex[:6]}',
    name='Missionary Agent',
    role=BotRole.PIONEER,
    traits=BotTraits(),
    credit=100.0
)
credit_system.create_account(agent.id, 100.0)

pioneer = PioneerBotWithClaude(agent, mission)
for i in range(5):
    pioneer.iterate(swarmbook, credit_system)
    swarmbook.add_vote(pioneer.proposals[-1].id if pioneer.proposals else 'x', f'agent-{i}', 'approve')

print(pioneer.status())
"
```

---

## Understanding Claude Reasoning

### Standard Mode (Fast, Default)
Claude thinks for ~100ms, returns answer directly.

**Use for**:
- Generating hypotheses
- Quick proposals
- Feedback analysis

**Cost**: ~$0.05 per call

```python
result = reasoner.propose_hypothesis(mission, agent, board_context)
```

### Extended Thinking Mode (Deep, Slower)
Claude thinks for ~10 seconds, shows reasoning.

**Use for**:
- Major decisions (spawn new bot? pivot mission?)
- Root cause analysis
- Impact assessment

**Cost**: ~$0.10 per call (more thinking = more tokens)

```python
result = reasoner.reason_with_extended_thinking(
    question="Complex decision...",
    budget_tokens=5000
)
# Returns: {"thinking": "...", "response": "..."}
```

---

## What Happens in Each Iteration

### Iteration 1
```
1. Pioneer analyzes mission (Claude: "Here's my strategy")
2. Pioneer proposes hypothesis (Claude: "I suggest...")
3. System waits for votes
```

### Iteration 2+
```
1. Check if proposal approved (2/3 votes)
   - If YES → execute, measure KPIs, report results
   - If NO → keep waiting (or timeout)
2. Pioneer learns from results (Claude: "Root cause was...")
3. Pioneer generates new hypothesis
```

### When Credit ≥ 100
```
1. Pioneer proposes spawning new bot (Claude: "We need a TestBot")
2. System creates offspring with mutated traits
3. New bot enters iteration loop
```

---

## File Structure

```
swarmbook/
├── README.md                    # Overview
├── CLAUDE_REASONING.md          # This guide
├── ARCHITECTURE.md              # System design
├── mission.template.md          # Your mission goes here
│
├── swarm/
│   ├── types.py               # Agent, Message, Mission types
│   ├── swarmbook.py           # Message board
│   ├── credit_system.py       # Credit economy
│   ├── mission.py             # Mission parsing
│   │
│   ├── orchestrator.py        # Main loop (without Claude)
│   ├── pioneer.py             # Pioneer bot (without Claude)
│   │
│   ├── claude_reasoner.py     # Claude API integration ⭐
│   └── pioneer_claude.py      # Pioneer bot with Claude ⭐
│
└── examples/
    ├── demo.py                 # Simple demo (no Claude)
    └── demo_claude.py          # Claude reasoning demo ⭐
```

---

## Common Patterns

### Pattern 1: Generate Proposal
```python
proposal = pioneer.propose_hypothesis(swarmbook, credit_system)
# Claude reads: mission + recent board messages
# Claude thinks: "What should we try next?"
# Result: Posted to SwarmBook
```

### Pattern 2: Evaluate Results
```python
results = pioneer.execute_plan_with_claude()
impact = pioneer.evaluate_results_with_claude(results)
# Claude simulates execution
# Claude analyzes KPI achievement
# Claude identifies root causes
```

### Pattern 3: Decide Bot Spawning
```python
spawn_proposal = pioneer.consider_spawning_with_claude(credit_system, swarmbook)
# Claude analyzes: what's missing?
# Claude proposes: new bot role + traits
# Result: Posted to board for voting
```

### Pattern 4: Deep Analysis (Extended Thinking)
```python
analysis = pioneer.reasoner.reason_with_extended_thinking(
    question="Should we pivot the mission?",
    budget_tokens=10000
)
print(analysis["thinking"])   # See Claude's reasoning
print(analysis["response"])   # Final answer
```

---

## Troubleshooting

### "ANTHROPIC_API_KEY not set"
```bash
export ANTHROPIC_API_KEY="sk-..."
# On Windows: set ANTHROPIC_API_KEY=sk-...
# Verify: echo $ANTHROPIC_API_KEY
```

### "Max token limit exceeded"
Claude has token limits. The message history grows, so every call includes context.

**Solutions**:
1. Run fewer iterations
2. Clear conversation history: `reasoner.clear_history()`
3. Use simpler missions (fewer KPIs)

### "Extended thinking timeout"
Extended thinking takes ~10-30 seconds per call.

**Wait it out** or reduce `budget_tokens`:
```python
analysis = reasoner.reason_with_extended_thinking(
    question="...",
    budget_tokens=3000  # Lower = faster
)
```

### "Votes not tallying correctly"
In the demo, you need to manually add votes:

```python
# Simulate community approval
swarmbook.add_vote(msg.id, "agent-sim-1", "approve")
swarmbook.add_vote(msg.id, "agent-sim-2", "approve")

# Check votes
votes = swarmbook.get_vote_count(msg.id)
print(votes)  # {"approve": 2, "reject": 0, "abstain": 0}
```

---

## Extending SwarmBook

### Add a New Bot Type
1. Create `swarm/bots/code_bot.py`
2. Extend `PioneerBotWithClaude`
3. Customize prompts for that bot's role

### Connect to Real Execution
1. Replace simulated execution with actual code runs
2. Measure real KPIs (test coverage, latency)
3. Feed results back to Claude

### Add Container Support
1. Integrate Docker or Podman
2. Run bot code in isolated containers
3. Claude stays in control, execution is sandboxed

### Add memU Persistence
1. Replace SQLite with memU backend
2. Agents keep 24/7 memory between sessions
3. Full state recovery from crashes

---

## Examples: Real Missions

### Mission 1: Build an API
```markdown
## Objective
Create a REST API for todo management with authentication

## KPIs
- API latency: <200ms (p99)
- Test coverage: ≥90%
- Docs: 100% endpoint coverage
- Security: 0 critical issues

## Constraints
- Python 3.12+
- FastAPI
- SQLite database
```

### Mission 2: Write Documentation
```markdown
## Objective
Document the SwarmBook codebase for new developers

## KPIs
- Coverage: 95% of functions documented
- Clarity: Code examples for each module
- Freshness: Updated within last week
- Links: No broken references

## Constraints
- Markdown format
- max 1000 words per section
```

### Mission 3: Optimize Performance
```markdown
## Objective
Reduce API latency from 500ms to 200ms

## KPIs
- p50 latency: <100ms
- p99 latency: <200ms
- Throughput: 1000 req/sec
- Error rate: <0.1%

## Constraints
- Don't change database schema
- Maintain backward compatibility
```

---

## Next Steps

1. **Run the demo**: `python examples/demo_claude.py`
2. **Read CLAUDE_REASONING.md**: Understand how Claude reasoning works
3. **Create your mission**: Copy mission.template.md and edit
4. **Extend it**: Add real task execution, containers, memU

---

## Support

- **Documentation**: See ARCHITECTURE.md, CLAUDE_REASONING.md
- **Issues**: Open GitHub issues
- **Examples**: Check examples/ directory

---

**SwarmBook + Claude = Intelligent organisms that reason about your problems.**
