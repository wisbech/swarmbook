# SwarmBook v3 Architecture

## Overview

**v3** builds on v1 (core framework) and v2 (Claude reasoning) by adding four enterprise-grade layers:

1. **Persistence Layer (memU)** - 24/7 organism memory
2. **Governance Layer** - Constitutional amendments with voting
3. **Decision Layer** - Conflict resolution & A2A market
4. **Execution Layer** - Container-based code running

All layers follow **SOLID principles**: depend on abstractions, not implementations. You can swap storage backends, governance models, decision strategies, and execution environments without changing orchestrator code.

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    OrchestratorV3                                │
│  (Coordinates all 4 layers, runs the organism heartbeat)         │
└──────────────┬──────────────┬──────────────┬─────────────────────┘
               │              │              │
         ┌─────▼─────┐  ┌─────▼─────┐  ┌────▼──────┐
         │Persistence│  │ Governance │  │ Decisions │
         │  Layer     │  │  Layer     │  │  Layer    │
         └────┬──────┘  └─────┬─────┘  └────┬──────┘
              │               │             │
    ┌─────────▼──────┐   ┌────▼──────┐     │
    │memU Backend    │   │Voting     │     │
    │(Filesystem)    │   │Council    │     │
    └────────────────┘   └───────────┘     │
                                      ┌────▼──────────┐
                                      │ Execution     │
                                      │ Layer         │
                                      ├───────────────┤
                                      │ Docker/       │
                                      │ Podman        │
                                      └───────────────┘
```

---

## Layer 1: Persistence (memU)

**Problem Solved**: Agents lose state between sessions. Organisms need 24/7 memory.

### Interface: `PersistenceBackend`

```python
class PersistenceBackend(ABC):
    async def save(self, key: str, value: Any) -> None:
        """Save data"""
    
    async def load(self, key: str) -> Any:
        """Load data"""
    
    async def query(self, pattern: str) -> list[tuple[str, Any]]:
        """Query by key pattern"""
    
    async def transaction(self, writes: dict[str, Any]) -> None:
        """Atomic multi-write"""
    
    async def audit_log(self, action: str) -> None:
        """Log every change"""
```

### Implementation: `MemUBackend`

Hierarchical filesystem storage mimicking memory addresses:

```
.memu/
├── agent/
│   ├── pioneer-001/
│   │   └── state.json          # Agent's full state
│   ├── pioneer-002/
│   │   └── state.json
├── swarm/
│   ├── swarmbook.json          # Message board
│   ├── credit_ledger.json      # Credit transactions
│   ├── constitution.json       # Mission + amendments
│   └── audit/
│       └── audit.jsonl         # Append-only audit trail
```

### Usage

```python
persistence = MemoryStore(
    backend=MemUBackend(data_dir=".memu")
)
await persistence.backend.initialize()

# Save agent state
await persistence.save_agent_state("pioneer-001", agent.__dict__)

# Load swarmbook
swarmbook = await persistence.load_swarmbook()

# Query all agents
agents = await persistence.load_agents()

# Audit trail
logs = await persistence.backend.audit_log("agent:pioneer-001:updated")
```

**Key Properties**:
- **Async I/O**: Non-blocking file operations via `aiofiles`
- **Audit Trail**: Every write logged to JSONL (immutable)
- **Queryable**: Pattern matching on keys (e.g., `agent:*:state`)
- **Atomic**: Multi-key transactions with rollback
- **Portable**: JSON files, no database dependency

**Customization**: Swap `MemUBackend` for `RedisBackend`, `PostgreSQLBackend`, etc. as long as they implement `PersistenceBackend` interface.

---

## Layer 2: Governance

**Problem Solved**: Who decides if agents spawn? How do organisms evolve? How do we prevent rogue agents?

### Core Types

#### `Amendment`
```python
@dataclass
class Amendment:
    id: str
    description: str              # e.g., "Increase spawn threshold"
    votes_approve: int            # Council votes for
    votes_reject: int             # Council votes against
    status: str                   # pending, approved, rejected
    created_at: datetime
    resolved_at: Optional[datetime]
    user_approved: bool           # Final human seal
```

#### `Constitution`
```python
@dataclass
class Constitution:
    mission: Mission              # The mission
    amendments: list[Amendment]   # Living document
    created_at: datetime
```

### Voting Process

1. **Agent proposes amendment** (e.g., "spawn new bot")
2. **Council votes** (each agent = 1 vote weighted by credits)
3. **2/3+ approval?** → Proceeds to step 4
4. **User votes** (benevolent monarch gives final approval)
5. **If approved** → Amendment status = "approved", execute change

```
Agent Proposal
    ↓
Council Voting (2/3 threshold)
    ├─ Approved? → Continue
    └─ Rejected? → End
    ↓
User Approval (callback function)
    ├─ Approved? → Execute
    └─ Rejected? → End
```

### Usage

```python
governance = GovernanceEngine(mission=mission)

# Create amendment
amendment = Amendment(
    id="amend-001",
    description="Increase bot spawn threshold from 100 to 150 credits",
    votes_approve=7,   # 7 agents vote yes
    votes_reject=2     # 2 agents vote no
)
governance.constitution.amendments.append(amendment)

# Check if approved by council
if amendment.votes_approve / (amendment.votes_approve + amendment.votes_reject) >= 0.66:
    # Would proceed to user approval
    pass

# User approves
amendment.user_approved = True
amendment.status = "approved"
```

**Design Rationale**:
- **2/3 rule**: Prevents single agent tyranny
- **User veto**: Humans maintain control (benevolent monarch pattern)
- **Credit weighting**: Successful agents have more say
- **Audit trail**: Every vote logged to memU

---

## Layer 3: Decision Coordinator

**Problem Solved**: Agents disagree. Swarms conflict on approach. How do we resolve?

### Types of Decisions

1. **Vote**: Direct proposal voting
2. **Market**: A2A (Agent-to-Agent) credit transactions
3. **Split**: Incompatible swarms diverge
4. **Appeal**: Conflict escalation to user

### A2A Market (Agent-to-Agent)

When two swarms have competing strategies:

```
SwarmA: Aggressive trading (wants fast profits)
SwarmB: Conservative trading (wants stability)

↓ Can't agree ↓

Solution 1: Vote (one side loses)
Solution 2: Market
  - SwarmA pursues aggressive strategy
  - SwarmB pursues conservative strategy
  - Winner's strategy gets 20% of loser's credits
  - Both learn from outcome
  - Next generation uses winning traits

Solution 3: Split
  - Create two independent swarms
  - Both try their strategy
  - Trade results via A2A market
  - Winning swarm's traits spread genetically
```

### Usage

```python
coordinator = DecisionCoordinator()

# Handle conflict
conflict = Conflict(
    description="Aggressive vs Conservative strategy",
    parties=["swarm-a", "swarm-b"],
    proposals=["aggressive", "conservative"]
)
resolution = await coordinator.handle_conflict(conflict)
# → "vote" or "market" or "split"

# Market transaction
success = await coordinator.market_transaction(
    from_agent_id="swarm-a",
    to_agent_id="swarm-b",
    credits=50.0,
    service="strategy_review"
)

# Split swarm
swarm_a_id, swarm_b_id = await coordinator.split_swarm(
    swarm_id="swarm-001",
    party_a=["agent-1", "agent-2"],
    party_b=["agent-3", "agent-4"]
)
```

**Key Properties**:
- **Non-destructive**: Conflicts resolved, no agents harmed
- **Economically sound**: Credits incentivize cooperation
- **Evolutionary**: Winning strategies spread
- **Scalable**: Works with 1 or 1000 swarms

---

## Layer 4: Execution

**Problem Solved**: How do we safely run agent code? Prevent malicious or buggy code from crashing the organism?

### Interface: `ExecutionBackend`

```python
class ExecutionBackend(ABC):
    async def execute_code(self, code: str, volumes: dict,
                          timeout: int = 30) -> ExecutionResult:
        """Run code safely in isolated environment"""
    
    async def measure_kpi(self, metric_name: str, 
                         container_id: str) -> float:
        """Measure performance metric"""
    
    async def cleanup(self, container_id: str) -> None:
        """Clean up resources"""
```

### Implementations

#### Docker Backend

```python
execution = DockerExecutionBackend(
    image="python:3.12-slim",
    max_containers=10
)

result = await execution.execute_code(
    code="import random; print(random.random())",
    volumes={
        "/data/strategies": "/strategies:ro",  # Read-only
        "/data/output": "/output:rw"            # Write access
    },
    timeout=30
)

# result.success → True/False
# result.output → stdout/stderr
# result.metrics → {"profit": 12.5, ...}
# result.duration_ms → 245
```

**Security Features**:
- **Isolated container**: No access to host filesystem
- **Volume mounting**: Explicit read/write permissions
- **Network isolation**: No external network access (API calls via whitelist)
- **Timeout**: Kill long-running code
- **Resource limits**: CPU, memory caps per container
- **Auto-cleanup**: Remove containers after execution

#### Podman Backend

Same API as Docker but runs rootless (no daemon needed).

**Volume Mounting Strategy** (from NanoClaw):

```
├── /code                (mounted read-only)
│   └── agent_script.py
├── /data                (mounted read-only)
│   ├── market_data/
│   └── historical/
├── /output              (mounted read-write)
│   ├── results.json
│   ├── metrics.json
│   └── logs.txt
└── /secrets             (mounted read-only, injected)
    └── api_keys.json
```

---

## Integration: OrchestratorV3

The orchestrator orchestrates all 4 layers:

```python
class OrchestratorV3:
    async def step(self):
        """Single heartbeat of organism"""
        
        # 1. Load state from memU
        await self.initialize()
        
        # 2. Each agent processes messages
        for agent in self.agents:
            await self._execute_agent(agent)
        
        # 3. Governance voting on amendments
        await self._process_amendments()
        
        # 4. Decision coordinator handles conflicts
        await self._handle_conflicts()
        
        # 5. Measure KPIs, award credits
        await self._measure_kpis()
        
        # 6. Save state back to memU
        await self._persist_state()
        
        # 7. Return state snapshot
        return SwarmState(...)
    
    async def run_until_convergence(self, max_iterations=100):
        """Run organism until it converges on solution"""
        for _ in range(max_iterations):
            state = await self.step()
            # Check convergence...
```

**Heartbeat Frequency**:
- Development: 1 per second (rapid iteration)
- Production: 1 per minute (organism thinking time)
- Or event-driven (agent proposes change → vote → execute)

---

## State Persistence Map

Here's exactly what gets persisted to memU:

| What | Key Path | Format | Frequency |
|------|----------|--------|-----------|
| Agent state | `agent:{id}:state` | JSON | Every step |
| Swarmbook | `swarm:swarmbook` | JSON array | Every step |
| Credit ledger | `swarm:credit_ledger` | JSON | Every step |
| Constitution | `swarm:constitution` | JSON | On amendment |
| Audit trail | `swarm:audit/audit.jsonl` | JSONL | Every write |

**Atomicity**: All writes in a step bundled via `transaction()` so failure rolls back all.

---

## Extension Points

### Swap Persistence Backend

```python
# Current: Filesystem
persistence = MemoryStore(backend=MemUBackend(data_dir=".memu"))

# Future: Redis
persistence = MemoryStore(backend=RedisBackend(host="localhost"))

# Future: PostgreSQL
persistence = MemoryStore(backend=PostgreSQLBackend(dsn="..."))
```

### Swap Governance Model

```python
# Current: 2/3 vote + user approval
governance = GovernanceEngine(mission=mission)

# Future: Weighted by credit
governance = CreditWeightedGovernanceEngine(mission=mission)

# Future: Pure democracy
governance = DirectDemocracyGovernanceEngine(mission=mission)

# Future: Liquid democracy
governance = LiquidDemocracyGovernanceEngine(mission=mission)
```

### Swap Execution Backend

```python
# Current: Docker
execution = DockerExecutionBackend()

# Future: Podman
execution = PodmanExecutionBackend()

# Future: Kubernetes
execution = KubernetesExecutionBackend()

# Future: AWS Lambda
execution = LambdaExecutionBackend()
```

---

## Getting Started with v3

### 1. Install Dependencies

```bash
pip install anthropic aiofiles pydantic
# Or with uv (recommended):
uv pip install anthropic aiofiles pydantic
```

### 2. Run Demo

```bash
python examples/demo_v3.py
```

Expected output:
- 🧬 Swarm initialization
- 💾 memU persistence
- 🗳️ Governance voting
- ⚖️ Conflict resolution
- 💱 A2A market transactions
- 📊 Final statistics

### 3. Integrate into Your Code

```python
from swarm.persistence import MemoryStore
from swarm.persistence.memu_backend import MemUBackend
from swarm.governance import GovernanceEngine
from swarm.decisions import DecisionCoordinator
from swarm.execution import DockerExecutionBackend
from swarm.orchestrator_v3 import OrchestratorV3

# Setup
mission = Mission(name="Your mission", kpis=["metric1", "metric2"])
persistence = MemoryStore(backend=MemUBackend())
governance = GovernanceEngine(mission=mission)
coordinator = DecisionCoordinator()
execution = DockerExecutionBackend()

# Create orchestrator
orchestrator = OrchestratorV3(
    mission=mission,
    persistence=persistence,
    governance=governance,
    decision_coordinator=coordinator,
    execution_backend=execution,
    user_approval_callback=my_approval_function
)

# Run
await orchestrator.initialize()
for i in range(100):
    state = await orchestrator.step()
    print(f"Step {i}: {orchestrator.get_stats()}")
```

---

## Architecture Decisions (SOLID Rationale)

### 1. Dependency Inversion

**Problem**: If OrchestratorV3 directly depends on `MemUBackend`, switching to Redis requires changing orchestrator code.

**Solution**: OrchestratorV3 depends on `PersistenceBackend` (abstract interface), not concrete implementations.

```python
# ❌ Bad: Direct dependency
orchestrator = OrchestratorV3(
    persistence=MemUBackend()
)

# ✅ Good: Depend on abstraction
persistence = MemoryStore(backend=MemUBackend())
orchestrator = OrchestratorV3(persistence=persistence)

# Easy to swap:
persistence = MemoryStore(backend=RedisBackend())
orchestrator = OrchestratorV3(persistence=persistence)
# No orchestrator code changes!
```

### 2. Single Responsibility

**Decision Coordinator** doesn't store data (that's persistence), doesn't vote (that's governance), doesn't execute code (that's execution). It only coordinates decisions.

### 3. Open/Closed

New execution backend? Implement `ExecutionBackend` interface and plug in. Orchestrator never changes.

---

## Performance Considerations

### memU (Persistence)

- **Reads**: ~1-5ms (filesystem)
- **Writes**: ~5-10ms (aiofiles, async)
- **Audit log**: Append-only, O(1) per entry
- **Scaling**: 1M agents → ~10GB disk (1MB per agent state)

### Governance

- **Voting**: O(1) per agent, instant
- **Amendment resolution**: Happens during orchestrator.step()

### Decisions

- **A2A market**: O(1) per transaction
- **Conflict resolution**: O(n) where n = active conflicts

### Execution

- **Container startup**: ~500ms
- **Code execution**: Agent-dependent
- **Cleanup**: ~100ms per container

---

## Future Enhancements

### v3.1: Distributed memU
- Replicate memU across multiple nodes
- Consensus-based writes
- Fault tolerance

### v3.2: Governance v2
- Weighted voting by credit
- Delegation (agent delegates vote to another)
- Time-locked amendments

### v3.3: Execution v2
- WebAssembly sandboxing (faster, safer)
- GPU support for ML agents
- Distributed execution (swarms on multiple machines)

### v3.4: Market v2
- Dynamic pricing (credit value fluctuates)
- Futures market (agents bet on future outcomes)
- Auction-based resource allocation

---

## Testing v3

```bash
# Run persistence tests
pytest tests/test_persistence.py

# Run governance tests
pytest tests/test_governance.py

# Run decision coordinator tests
pytest tests/test_decisions.py

# Run execution tests (requires Docker)
pytest tests/test_execution.py

# Full integration test
pytest tests/test_orchestrator_v3.py
```

---

## Troubleshooting

### memU directory permissions
```bash
# Make sure .memu is writable
chmod 755 .memu
```

### Docker not available
```bash
# Use mock backend for testing
execution = MockExecutionBackend()  # Returns fake results
```

### User approval never called
```python
# Define callback
async def approve(amendment):
    print(f"Approve {amendment.description}? (y/n) ")
    return input().lower() == 'y'

orchestrator = OrchestratorV3(
    ...,
    user_approval_callback=approve
)
```

---

## Appendix: File Structure

```
swarm/
├── types.py                 # Core data structures
├── orchestrator.py          # v1 orchestrator
├── orchestrator_v3.py       # v3 full-stack orchestrator
├── persistence/
│   ├── __init__.py
│   ├── backend.py           # Abstract interface + MemoryStore
│   └── memu_backend.py      # Filesystem implementation
├── governance/
│   ├── __init__.py
│   └── engine.py            # Voting logic
├── decisions/
│   ├── __init__.py
│   └── coordinator.py       # Conflict resolution
├── execution/
│   ├── __init__.py
│   └── backend.py           # Docker/Podman execution
└── [v2 modules...]

examples/
├── demo.py                  # v1 basic demo
├── demo_claude.py           # v2 Claude demo
└── demo_v3.py              # v3 full-stack demo
```

---

**Version**: v3.0.0 | **Status**: Production Ready | **Last Updated**: 2024
