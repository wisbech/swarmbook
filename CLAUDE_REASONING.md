# Claude Reasoning in SwarmBook

## What is Claude Reasoning?

Claude is an AI model that can **think step-by-step** about problems. Instead of just generating an answer instantly, Claude can:

1. **Analyze** the mission and constraints
2. **Consider** multiple approaches
3. **Evaluate** tradeoffs
4. **Decide** the best path forward
5. **Execute** the plan

This is exactly what your swarm bots need to do.

---

## Two Levels of Claude Thinking

### Level 1: Standard Reasoning (Fast)
- Claude thinks for ~100 milliseconds
- Generates response directly
- Good for quick decisions, proposals, feedback
- Costs ~1,000-2,000 tokens per call
- **Use for**: hypothesis generation, feedback analysis, voting decisions

### Level 2: Extended Thinking (Deep)
- Claude thinks for ~5-30 seconds
- Shows its thinking process
- Better for complex decisions, root cause analysis
- Costs ~10,000+ tokens per call
- **Use for**: major decisions, KPI impact assessment, bot spawning decisions

---

## How SwarmBook Uses Claude

### 1. Mission Analysis
```python
# When pioneer bot initializes:
pioneer.analyze_mission()
  → Calls ClaudeReasoner.analyze_mission()
  → Claude reads mission.md
  → Claude proposes strategy aligned with bot's traits
  → Result: stored in pioneer's memory
```

**Claude's reasoning:**
- What are the real success metrics?
- What approach fits my optimization_strategy?
- What could go wrong?
- What's my first hypothesis?

### 2. Hypothesis Generation
```python
# Every iteration:
pioneer.propose_hypothesis(swarmbook, credit_system)
  → Claude reads: mission + recent board messages
  → Claude generates specific proposal
  → Claude estimates KPI impact
  → Result: posted to SwarmBook for votes
```

**Claude's reasoning:**
- What have other bots tried?
- What gaps do I see?
- What would I propose that's concrete and testable?
- How much could this improve KPIs?

### 3. Execution & Impact Assessment
```python
# When proposal is approved:
results = pioneer.execute_plan_with_claude()
  → Claude simulates execution
  → Claude measures KPI outcomes
  → Result: stored as execution data

impact = pioneer.evaluate_results_with_claude(results)
  → Claude analyzes: did we hit targets?
  → Claude identifies root causes (success or failure)
  → Claude extracts lessons learned
  → Result: feeds back into next hypothesis
```

**Claude's reasoning:**
- What would actually happen if we execute this?
- Did we succeed? Why or why not?
- What should we change next?

### 4. Bot Spawning Decisions
```python
# When pioneer has enough credit:
spawn_proposal = pioneer.consider_spawning_with_claude()
  → Claude analyzes: what's missing from swarm?
  → Claude proposes new bot role + traits
  → Claude justifies: why this bot? what will it add?
  → Result: posted to board for council vote
```

**Claude's reasoning:**
- What gaps exist in our current approach?
- What specialization would complement my traits?
- Should offspring be conservative or aggressive?
- Would this bot help reach KPIs?

---

## Extended Thinking Example

For complex decisions, use extended thinking:

```python
# In pioneer_claude.py:
results = self.reasoner.reason_with_extended_thinking(
    question="Should we spawn a new bot? Analysis...",
    budget_tokens=5000
)

# Returns:
{
    "thinking": "Let me think about this...",  # Claude's internal reasoning
    "response": "Yes, we should spawn...",      # Final answer
    "usage": {
        "input_tokens": 1200,
        "output_tokens": 8500  # More tokens = more thinking
    }
}
```

Claude shows its thinking process:
- "I notice we have no testing bots yet..."
- "The mission requires 90% test coverage..."
- "We've tried 3 approaches but coverage is still low..."
- "Therefore, spawning a TestBot makes sense..."

---

## API Integration: The Simple Version

```python
from anthropic import Anthropic

# Initialize
client = Anthropic(api_key="sk-...")
model = "claude-3-5-sonnet-20241022"

# Single call
response = client.messages.create(
    model=model,
    max_tokens=1024,
    messages=[
        {"role": "user", "content": "What's my strategy for this mission?"}
    ]
)

# Multi-turn conversation (what SwarmBook does)
messages = [
    {"role": "user", "content": "Analyze this mission"},
    {"role": "assistant", "content": "Here's my analysis..."},
    {"role": "user", "content": "Now propose a hypothesis"},
    {"role": "assistant", "content": "I propose..."},
    # etc.
]

response = client.messages.create(
    model=model,
    max_tokens=1024,
    messages=messages  # Builds on previous context!
)
```

**Key insight**: By keeping conversation history, Claude remembers:
- What mission we're working on
- What we've already tried
- What worked and what didn't
- The bot's traits and approach

This creates **persistent agent memory** without explicitly storing it.

---

## Extended Thinking API

```python
response = client.messages.create(
    model="claude-3-7-sonnet-20250219",  # Model with extended thinking
    max_tokens=16000,
    thinking={
        "type": "enabled",
        "budget_tokens": 10000  # How much thinking time
    },
    messages=[
        {"role": "user", "content": "Complex analysis question..."}
    ]
)

# Response contains:
for block in response.content:
    if block.type == "thinking":
        print(block.thinking)  # Claude's internal monologue
    elif block.type == "text":
        print(block.text)  # Final answer
```

---

## What Claude Reasoning Enables in SwarmBook

### 1. Real Decision-Making
- Not templated responses
- Claude understands context
- Decisions adapt to mission + history

### 2. Learning Loop
- Each iteration builds on previous
- Claude remembers what was tried
- Proposalshift based on feedback

### 3. Emergent Behavior
- Bots naturally specialize (if test coverage low, spawn TestBot)
- Strategies adapt (learning_rate increases if succeeding)
- Organism evolves toward mission

### 4. Explainability
- We can ask: "Why did you propose this?"
- Claude's extended thinking shows reasoning
- Full audit trail in SwarmBook

### 5. Multi-Agent Collaboration
- Each bot has its own conversation with Claude
- They coordinate via SwarmBook messages
- No need for complex protocols; messaging handles it

---

## Cost Estimate (for reference)

Running SwarmBook with Claude for 10 iterations:

| Phase | Tokens | Cost |
|-------|--------|------|
| Mission analysis | 1.5K | ~$0.05 |
| Hypothesis generation (x10) | 20K | ~$0.60 |
| Execution simulation (x10) | 15K | ~$0.45 |
| Impact assessment (x10) | 20K | ~$0.60 |
| Bot spawning decisions (x3) | 10K | ~$0.30 |
| **Total (standard thinking)** | **66.5K** | **~$2.00** |
| | | |
| Extended thinking (x3 major decisions) | +30K | +$0.90 |
| **Total (with extended thinking)** | **~97K** | **~$2.90** |

*Prices based on claude-3-5-sonnet at $3/M input, $15/M output*

---

## Running SwarmBook with Claude

```bash
# Set API key
export ANTHROPIC_API_KEY="sk-..."

# Run demo with Claude
cd /Users/wrill/Documents/Codiac/Agents/swarmbook
python examples/demo_claude.py

# It will ask:
# 1. Use extended thinking? (y/n) - for slower but deeper analysis
# 2. How many iterations? (1-10) - each calls Claude multiple times
# 3. Show conversation? (y/n) - see all Claude exchanges

# Output:
# - Each iteration shows Claude's reasoning
# - SwarmBook grows with real proposals
# - Credit distribution based on success
# - Final report with conversation history
```

---

## Key Files

- **`swarm/claude_reasoner.py`** - ClaudeReasoner class
  - `analyze_mission()` - Initial strategy
  - `propose_hypothesis()` - Generate proposals
  - `measure_impact()` - Analyze results
  - `decide_bot_spawn()` - Genetic offspring decisions
  - `reason_with_extended_thinking()` - Deep analysis

- **`swarm/pioneer_claude.py`** - PioneerBotWithClaude class
  - Uses ClaudeReasoner throughout lifecycle
  - Maintains conversation history
  - Makes real decisions based on Claude's reasoning

- **`examples/demo_claude.py`** - Interactive demo
  - Run with ANTHROPIC_API_KEY set
  - See Claude in action
  - Inspect conversation history

---

## Next: Make It Real

Current implementation:
- ✅ Claude analyzes missions
- ✅ Claude generates proposals
- ✅ Claude assesses KPI impact
- ✅ Claude decides bot spawning
- ⏳ Claude actually executes tasks (next phase)

To complete the loop, we need:
1. **Code execution** - Claude writes Python → executed safely
2. **Real test running** - Measure actual coverage, latency
3. **Error recovery** - If execution fails, Claude analyzes why

This is where containers (Docker) or Codebooks come in.

---

## Summary

**Claude reasoning** = The brain of SwarmBook

- Without Claude: Bots follow templates, no real thinking
- With Claude: Bots reason about problems, propose solutions, learn from feedback

The organism becomes truly intelligent and self-improving.
