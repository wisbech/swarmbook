# Mission Template

Replace this with your actual mission. The swarm will read this and infer success criteria.

## Objective

[Describe what you want to build or solve]

Example: "Build a production-grade REST API for user authentication with OAuth2 support."

## Success Criteria (KPIs)

Optional—SwarmBook can infer these, but you can be explicit:

- KPI 1: [Metric] ≥ [Target]
- KPI 2: [Metric] ≤ [Target]

Example:
- API latency (p99): < 200ms
- Test coverage: ≥ 90%
- Security scan: 0 critical issues

## Constraints

- [Technology constraint]
- [Timeline constraint]
- [Resource constraint]

Example:
- Must use Python 3.12+
- Must run on Linux
- Single-process (no microservices)

## Background

Why this mission? What problems are we solving?

## Success Looks Like

[Describe the end state]

Example: "Users can authenticate with OAuth2 in < 50 lines of code. API handles 10k requests/sec with <200ms latency."

---

## SwarmBook System Parameters

(Optional—SwarmBook defaults are reasonable)

```yaml
# How often to spawn new hypotheses (in iterations)
hypothesis_interval: 10

# Credit threshold to propose new bot
credit_threshold_for_spawn: 100

# Voting window (iterations)
voting_window: 5

# Majority threshold for bot changes (0-1)
majority_threshold: 0.66

# Memory backend: "sqlite" or "memu"
memory_backend: "sqlite"
```

---

## Pioneer Bot Profile

(Optional—SwarmBook uses sensible defaults)

```yaml
# How the pioneer bot approaches problems
optimization_strategy: "gradient_descent"  # or "monte_carlo", "evolutionary"
learning_rate: 0.1
mutation_rate: 0.05
risk_tolerance: "moderate"  # or "conservative", "aggressive"
```
