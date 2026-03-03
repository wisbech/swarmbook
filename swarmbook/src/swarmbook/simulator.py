"""
Simulator - Run agents in simulated market
KISS: Simple price simulation + basic trading logic
"""
from dataclasses import dataclass
from typing import Optional, TYPE_CHECKING
import random
import math

# Credit conversion factor: 1% return = 100 credits
CREDIT_CONVERSION_FACTOR = 100

if TYPE_CHECKING:
    from swarmbook.agent import Agent
class Trade:
    """A single trade"""
    agent: str
    action: str  # buy, sell, hold
    price: float
    size: float
    timestamp: int
    pnl: float = 0.0  # profit/loss when closed


@dataclass
class MarketData:
    """Price data at a point in time"""
    price: float
    timestamp: int
    volume: float = 1000.0
    
    @property
    def ma_fast(self) -> float:
        return self.price  # Simplified
    
    @property
    def ma_slow(self) -> float:
        return self.price  # Simplified


class SimulatedMarket:
    """Simple random walk market simulation"""
    
    def __init__(self, initial_price: float = 100.0, trend: float = 0.0):
        self.price = initial_price
        self.trend = trend  # Positive = up trend, negative = down
        self.timestamp = 0
        self.history = [self.price]
    
    def step(self, volatility: float = 0.02) -> MarketData:
        """Generate next price point"""
        # Random walk with trend
        change = random.gauss(self.trend, volatility)
        self.price *= (1 + change)
        self.price = max(1.0, self.price)  # Floor at 1
        self.timestamp += 1
        self.history.append(self.price)
        return MarketData(price=self.price, timestamp=self.timestamp)
    
    def get_ma(self, period: int) -> float:
        """Simple moving average"""
        if len(self.history) < period:
            return self.price
        return sum(self.history[-period:]) / period
    
    def get_volatility(self, period: int = 20) -> float:
        """Calculate recent volatility"""
        if len(self.history) < period:
            return 0.02
        prices = self.history[-period:]
        returns = [prices[i] / prices[i-1] - 1 for i in range(1, len(prices))]
        return math.sqrt(sum(r*r for r in returns) / len(returns))


class Simulator:
    """Run agents through trading simulation"""
    
    def __init__(self, market: Optional[SimulatedMarket] = None):
        self.market = market or SimulatedMarket(trend=0.0005)  # Slight upward bias
        self.trades: list[Trade] = []
        self.positions: dict[str, float] = {}  # agent -> size (positive=long)
        self.cash: dict[str, float] = {}  # agent -> cash
        
    def initialize_agent(self, agent_name: str, initial_cash: float = 1000.0):
        """Start agent with cash"""
        self.cash[agent_name] = initial_cash
        self.positions[agent_name] = 0.0
    
    def run_agent(self, agent, steps: int = 100) -> dict:
        """Run single agent through simulation"""
        self.initialize_agent(agent.name, 1000.0)
        
        portfolio_values = [1000.0]
        wins, losses = 0, 0
        
        for i in range(steps):
            # Get market data
            market_data = self.market.step()
            
            # Get MAs for decision
            ma_fast = self.market.get_ma(agent.dna.entry_lookback)
            ma_slow = self.market.get_ma(agent.dna.entry_lookback + 10)
            
            # Agent decides
            action = agent.think({'price': market_data.price, 'ma_fast': ma_fast, 'ma_slow': ma_slow})
            
            # Execute trade
            current_price = market_data.price
            position = self.positions[agent.name]
            cash = self.cash[agent.name]
            
            if action == "buy" and cash > 0:
                # Buy with position_size % of portfolio
                size = (portfolio_values[-1] * agent.dna.position_size) / current_price
                cost = size * current_price
                if cost <= cash:
                    self.positions[agent.name] += size
                    self.cash[agent.name] -= cost
                    self.trades.append(Trade(
                        agent=agent.name,
                        action="buy",
                        price=current_price,
                        size=size,
                        timestamp=i
                    ))
            
            elif action == "sell" and position > 0:
                # Sell position
                proceeds = position * current_price
                self.cash[agent.name] += proceeds
                pnl = (current_price - self.trades[-1].price) * position if self.trades else 0
                self.trades.append(Trade(
                    agent=agent.name,
                    action="sell",
                    price=current_price,
                    size=position,
                    timestamp=i,
                    pnl=pnl
                ))
                if pnl > 0:
                    wins += 1
                else:
                    losses += 1
                self.positions[agent.name] = 0
            
            # Check stop loss / take profit
            if len(self.trades) > 0 and self.positions.get(agent.name, 0) > 0:
                entry_price = self.trades[-1].price
                drawdown = (current_price - entry_price) / entry_price
                
                if drawdown < -agent.dna.stop_loss:
                    # Stop loss triggered
                    proceeds = self.positions[agent.name] * current_price
                    self.cash[agent.name] += proceeds
                    self.trades.append(Trade(
                        agent=agent.name,
                        action="sell",
                        price=current_price,
                        size=self.positions[agent.name],
                        timestamp=i,
                        pnl=-(agent.dna.stop_loss * entry_price)
                    ))
                    losses += 1
                    self.positions[agent.name] = 0
                
                elif drawdown > agent.dna.take_profit:
                    # Take profit triggered
                    proceeds = self.positions[agent.name] * current_price
                    self.cash[agent.name] += proceeds
                    self.trades.append(Trade(
                        agent=agent.name,
                        action="sell",
                        price=current_price,
                        size=self.positions[agent.name],
                        timestamp=i,
                        pnl=agent.dna.take_profit * entry_price
                    ))
                    wins += 1
                    self.positions[agent.name] = 0
            
            # Calculate portfolio value
            portfolio = self.cash[agent.name] + self.positions.get(agent.name, 0) * current_price
            portfolio_values.append(portfolio)
        
        # Close any open position
        if self.positions.get(agent.name, 0) > 0:
            proceeds = self.positions[agent.name] * self.market.price
            self.cash[agent.name] += proceeds
        
        # Calculate final metrics
        final_value = self.cash[agent.name]
        total_return = (final_value - 1000.0) / 1000.0
        
        # Max drawdown
        peak = max(portfolio_values)
        drawdown = (peak - min(portfolio_values)) / peak if peak > 0 else 0
        
        # Sharpe ratio (simplified)
        returns = [portfolio_values[i] / portfolio_values[i-1] - 1 for i in range(1, len(portfolio_values))]
        avg_return = sum(returns) / len(returns) if returns else 0
        std_return = math.sqrt(sum((r - avg_return)**2 for r in returns) / len(returns)) if returns else 1
        sharpe = (avg_return / std_return * math.sqrt(252)) if std_return > 0 else 0
        
        return {
            'agent': agent.name,
            'final_value': final_value,
            'total_return': total_return,
            'max_drawdown': drawdown,
            'sharpe_ratio': sharpe,
            'wins': wins,
            'losses': losses,
            'trades': len(self.trades),
            'win_rate': wins / (wins + losses) if (wins + losses) > 0 else 0,
        }


def run_tournament(swarm, steps_per_agent: int = 100) -> list[tuple["Agent", dict]]:
    """Run all active agents and rank by performance"""
    from swarmbook.agent import Agent
    
    results = []
    
    for name, agent in swarm.active.items():
        # Fresh market for each agent
        market = SimulatedMarket(trend=0.0005)
        sim = Simulator(market)
        
        result = sim.run_agent(agent, steps_per_agent)
        results.append((agent, result))
        
        # Update agent state
        agent.state.wins += result['wins']
        agent.state.losses += result['losses']
        agent.state.credits += result['total_return'] * CREDIT_CONVERSION_FACTOR
    
    # Rank by total return
    results.sort(key=lambda x: x[1]['total_return'], reverse=True)
    return results
