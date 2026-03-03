"""
SwarmBook - KISS self-evolving agent swarm
"""
from swarmbook.agent import Agent, AgentDNA, AgentState, create_pioneer
from swarmbook.swarm import Swarm, Mission
from swarmbook.governance import Governance, ProposalType, CreditLedger
from swarmbook.simulator import Simulator, SimulatedMarket, run_tournament

__version__ = "2.0.0"

__all__ = [
    'Agent',
    'AgentDNA', 
    'AgentState',
    'create_pioneer',
    'Swarm',
    'Mission',
    'Governance',
    'ProposalType',
    'CreditLedger',
    'Simulator',
    'SimulatedMarket',
    'run_tournament',
]
