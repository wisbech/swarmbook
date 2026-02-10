# SwarmBook Architecture

## System Components

### 1. Types (`swarm/types.py`)
Core data structures:
- **Agent** - Bot with ID, role, traits, credit balance
- **BotTraits** - Genetic traits (optimization_strategy, learning_rate, mutation_rate, risk_tolerance)
- **Message** - SwarmBook message with type, content, votes, credit earned
- **Mission** - User-defined objective with KPIs and constraints
- **CreditTransaction** - Record of credit earned/spent

### 2. SwarmBook (`swarm/swarmbook.py`)
Shared message board:
- Agents post hypotheses, solutions, votes
- Messages have lifecycle: pending → approved/rejected → archived
- Only successful messages persist to storage
- Ephemeral messages deleted at session end
- Full voting capability (add_vote, get_vote_count)

### 3. Credit System (`swarm/credit_system.py`)
Economic engine:
- Agents earn credit when KPIs succeed
- Credit = voting weight in council decisions
- Full transaction ledger (who earned what, when, why)
- Spending credit for bot spawning or proposals
- Proportional credit distribution across contributing agents

### 4. Pioneer Bot (`swarm/pioneer.py`)
Seed agent:
- Reads mission.md and internalizes objectives
- Proposes hypotheses to SwarmBook
- Executes approved plans and measures KPIs
- Learns and adapts from failures
- Can spawn offspring bots with genetic mutations
- State machine: initialized → analyzing → proposing → voting → executing → learning → spawning

### 5. Orchestrator (`swarm/orchestrator.py`)
Main loop:
- Initializes pioneer bot
- Spawns offspring bots based on proposals
- Runs iteration loop (pioneer acts → votes tallied → results archived)
- Manages credit distribution and KPI measurement
- Produces audit trails and final reports

### 6. Mission Parser (`swarm/mission.py`)
Parses mission.md:
- Extracts objective, KPIs, constraints, background
- Validates mission completeness
- Used to initialize orchestrator

---

## State Machine: Pioneer Bot Lifecycle

```
INITIALIZED
    ↓ analyze_mission()
ANALYZING
    ↓ propose_hypothesis()
PROPOSING
    ↓ (wait for votes)
WAITING_FOR_FEEDBACK
    ├─ votes ≥ 2/3 → EXECUTING
    └─ votes < 2/3 → WAITING (or timeout → LEARNING)
    ↓ execute_plan()
EXECUTING
    ↓ measure_kpis()
MEASURING
    ├─ success → award credit
    ├─ failure → no credit
    └─ report_results()
    ↓ check credit balance
REPORTING
    ├─ credit ≥ threshold → consider_spawning()
    └─ credit < threshold → LEARNING
    ↓ spawn_offspring()
SPAWNING
    ↓ learn_and_adapt()
LEARNING
    ↓ (next iteration)
ANALYZING (loop)
```

---

## Data Flow: Mission to Results

```
mission.md (user input)
    ↓
OrchestrationInit
    ├─ Parse mission
    ├─ Create pioneer bot
    ├─ Create SwarmBook + CreditSystem
    └─ Start iteration loop
    ↓
Pioneer Iteration
    ├─ Read mission context
    ├─ Analyze current SwarmBook
    ├─ Propose hypothesis (post to SwarmBook)
    ├─ Wait for votes (2/3 threshold)
    ├─ Execute (if approved)
    ├─ Measure KPIs
    ├─ Award credit proportionally
    ├─ Learn/adapt traits
    └─ Consider spawning offspring
    ↓
OffspringBot Spawning
    ├─ Inherit parent traits
    ├─ Apply mutations
    ├─ Post to SwarmBook for vote
    ├─ If approved: charge parent credit, create new agent
    └─ New bot enters iteration loop
    ↓
Persistence
    ├─ Successful messages → archived
    ├─ Credit ledger → stored
    ├─ Voting records → stored
    └─ Session transcript → exported
```

---

## Voting Mechanics

**Proposal Posted:**
```json
{
  "type": "hypothesis | bot_spawn | mission_pivot",
  "proposer": "agent-id",
  "content": "...",
  "voting_window": 5 iterations,
  "required_approval": 0.66 (2/3)
}
```

**Voting:**
- Each agent can vote: APPROVE, REJECT, ABSTAIN
- Vote weight: proportional to agent's credit balance
- OR simple count (1 vote per agent, regardless of credit)

**Decision:**
- If approval_rate ≥ 66%: Status = APPROVED
- If rejection_rate > 33%: Status = REJECTED
- User can override (veto or force accept)

**After Decision:**
- Approved messages → can be executed
- Rejected messages → archived (for audit trail)
- Successful executions → credit awarded to all voters + executor

---

## Genetic Inheritance

**Pioneer Traits:**
```
optimization_strategy: "gradient_descent"
learning_rate: 0.1
mutation_rate: 0.05
risk_tolerance: "moderate"
```

**Offspring Traits (with mutations):**
```
optimization_strategy: "monte_carlo" (mutated from parent set)
learning_rate: 0.08 (mutated ±20% from parent)
mutation_rate: 0.06 (mutated ±20% from parent)
risk_tolerance: "moderate" (inherited unchanged)
specialization: "code" (NEW: specialized role)
```

**Mutation Probability:**
- Guided by recent KPI success
- Successful traits more likely to be inherited
- Failed traits have lower mutation chance
- Random mutations prevent local optima

---

## Credit Economy

**Earning:**
- Task completion: +25 credit
- KPI achievement: +50 credit (per bot)
- Successful proposal: +10 credit (to voters + proposer)

**Spending:**
- Spawning new bot: -50 credit (from parent)
- Proposing major change: -10 credit

**Voting Power:**
- Simple model: 1 credit = 1 vote weight
- Could be non-linear (logarithmic to prevent domination)
- Could be capped (max 10% voting power per agent)

**Distribution:**
- Proportional to contribution
- All agents on winning path get credit
- Majority agents get credit for voting

---

## Transparency & Audit Trail

Every decision recorded:
```
timestamp | agent_id | action | amount | reason | related_messages
2025-02-10T14:30:00 | pioneer-001 | award_credit | 50 | kpi_achievement | msg-abc123
2025-02-10T14:35:00 | bot-002 | propose_spawn | - | - | msg-def456
2025-02-10T14:40:00 | council | approve | - | 2/3 vote | msg-def456
2025-02-10T14:45:00 | bot-002 | spawn | - | accepted_proposal | msg-def456
```

**Questions answerable from audit trail:**
- "Why was bot X defunded?" → Look up voting record
- "How much credit did Y earn?" → Sum transactions for Y
- "What missions succeeded?" → Check KPI metrics
- "How did the swarm evolve?" → Trace bot spawning tree

---

## Extension Points (Future)

1. **Claude API Integration** - Real decision-making in pioneer
2. **Container Execution** - Docker isolation for bot execution
3. **memU Integration** - Persistent state backend
4. **Multi-mission** - Parallel swarms on different missions
5. **Human-in-the-loop** - UI for human approval/veto
6. **Analytics Dashboard** - Real-time swarm visualization
7. **Skill Framework** - Pluggable bot skills/capabilities
8. **Event System** - Async message passing between bots

---

## Running the System

```bash
# Install
uv pip install -e .

# Run demo
python examples/demo.py

# Run with custom mission
cp mission.template.md mission.md
# Edit mission.md
python -m swarm.orchestrator

# Interactive mode (future)
python -m swarm.cli --interactive
```

---

**Next Steps:**

1. Claude API integration (real bot reasoning)
2. Container support (safe execution)
3. memU storage backend
4. Web UI for SwarmBook visualization
5. Multi-bot coordination algorithms
