"""Claude integration for PioneerBot reasoning"""

import json
import os
from anthropic import Anthropic

from swarm.types import Agent, Message, MessageType, Mission


class ClaudeReasoner:
    """Interface to Claude for agent reasoning"""
    
    def __init__(self, api_key: str = None):
        """Initialize Claude client"""
        self.client = Anthropic(api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"))
        self.model = "claude-3-5-sonnet-20241022"  # Latest Claude model
        self.conversation_history = []
    
    def analyze_mission(self, mission: Mission, agent: Agent) -> str:
        """Use Claude to analyze mission and create strategy"""
        
        prompt = f"""
You are {agent.name}, a specialized bot in a multi-agent swarm.

Your traits:
- Optimization strategy: {agent.traits.optimization_strategy}
- Learning rate: {agent.traits.learning_rate}
- Risk tolerance: {agent.traits.risk_tolerance}
- Role: {agent.role.value}

The swarm's mission is:
{mission.to_prompt()}

Your job: Analyze this mission and propose a strategy to solve it.

Think step-by-step:
1. What are the core challenges?
2. What are the success metrics?
3. What's your approach?
4. What could go wrong?
5. What would you propose as the first step?

Be concise but thorough.
"""
        
        response = self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}]
        )
        
        analysis = response.content[0].text
        self.conversation_history.append({
            "role": "user",
            "content": prompt
        })
        self.conversation_history.append({
            "role": "assistant",
            "content": analysis
        })
        
        return analysis
    
    def propose_hypothesis(self, mission: Mission, agent: Agent, 
                         board_context: list[Message]) -> str:
        """Generate a specific proposal based on mission + board context"""
        
        board_summary = self._summarize_board(board_context)
        
        prompt = f"""
Looking at what's been discussed so far:
{board_summary}

Propose a concrete next step to solve the mission: {mission.objective}

Your proposal should:
1. Build on existing discussions
2. Be executable (specific, not vague)
3. Include expected KPI impact
4. Address one clear objective

Format your response as:
## Proposal: [Title]

### Objective
[What we're trying to achieve]

### Approach
[How we'll do it]

### Expected KPI Impact
[Which KPIs improve, by how much]

### Success Criteria
[How we'll know if it worked]
"""
        
        response = self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            messages=self.conversation_history + [
                {"role": "user", "content": prompt}
            ]
        )
        
        proposal = response.content[0].text
        self.conversation_history.append({
            "role": "user",
            "content": prompt
        })
        self.conversation_history.append({
            "role": "assistant",
            "content": proposal
        })
        
        return proposal
    
    def evaluate_feedback(self, feedback: list[str], proposal: str) -> dict:
        """Analyze community feedback and decide how to adapt"""
        
        prompt = f"""
My proposal was:
{proposal}

Community feedback:
{json.dumps(feedback, indent=2)}

Analyze this feedback and recommend:
1. Should we proceed with this proposal?
2. Should we modify it based on feedback?
3. Should we pivot to something different?

Provide a JSON response with:
{{
  "recommendation": "proceed | modify | pivot",
  "reasoning": "...",
  "adaptation": "...",
  "confidence": 0.0-1.0
}}
"""
        
        response = self.client.messages.create(
            model=self.model,
            max_tokens=512,
            messages=self.conversation_history + [
                {"role": "user", "content": prompt}
            ]
        )
        
        text = response.content[0].text
        
        # Extract JSON from response
        try:
            import re
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
            else:
                result = {
                    "recommendation": "proceed",
                    "reasoning": text,
                    "adaptation": "None",
                    "confidence": 0.5
                }
        except:
            result = {
                "recommendation": "proceed",
                "reasoning": text,
                "adaptation": "None",
                "confidence": 0.5
            }
        
        return result
    
    def measure_impact(self, execution_results: dict, kpi_targets: dict) -> dict:
        """Analyze execution results against KPI targets"""
        
        prompt = f"""
We executed a proposal. Here are the results:

Execution Results:
{json.dumps(execution_results, indent=2)}

Target KPIs:
{json.dumps(kpi_targets, indent=2)}

Analyze:
1. Did we achieve our KPI targets?
2. What went well?
3. What didn't work?
4. Why (root cause)?
5. What should we try next?

Respond in JSON format:
{{
  "kpi_achievement": {{"metric": percentage}},
  "success": true|false,
  "root_cause_analysis": "...",
  "lessons_learned": ["...", "..."],
  "next_steps": "..."
}}
"""
        
        response = self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            messages=self.conversation_history + [
                {"role": "user", "content": prompt}
            ]
        )
        
        text = response.content[0].text
        
        try:
            import re
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
            else:
                result = {
                    "success": False,
                    "root_cause_analysis": text,
                    "lessons_learned": [],
                    "next_steps": ""
                }
        except:
            result = {
                "success": False,
                "root_cause_analysis": text,
                "lessons_learned": [],
                "next_steps": ""
            }
        
        return result
    
    def decide_bot_spawn(self, credit_balance: float, 
                        mission: Mission, gaps: list[str]) -> dict:
        """Decide if we should spawn a new bot, and what kind"""
        
        prompt = f"""
I'm a {self.model} bot with {credit_balance} credit accumulated.

Mission: {mission.objective}
Gaps we're seeing: {json.dumps(gaps)}

Should I spawn a new specialized bot? 

If yes, what role and traits?

Respond in JSON:
{{
  "should_spawn": true|false,
  "reasoning": "...",
  "bot_role": "code|test|review|docs|security|devops|general",
  "bot_traits": {{
    "optimization_strategy": "gradient_descent|monte_carlo|evolutionary",
    "learning_rate": 0.1,
    "mutation_rate": 0.05,
    "risk_tolerance": "conservative|moderate|aggressive"
  }},
  "cost": 50.0
}}
"""
        
        response = self.client.messages.create(
            model=self.model,
            max_tokens=512,
            messages=self.conversation_history + [
                {"role": "user", "content": prompt}
            ]
        )
        
        text = response.content[0].text
        
        try:
            import re
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
            else:
                result = {
                    "should_spawn": False,
                    "reasoning": text,
                    "bot_role": "general",
                    "cost": 50.0
                }
        except:
            result = {
                "should_spawn": False,
                "reasoning": text,
                "bot_role": "general",
                "cost": 50.0
            }
        
        return result
    
    def reason_with_extended_thinking(self, question: str, budget_tokens: int = 10000) -> dict:
        """Use Claude's extended thinking for deeper analysis
        
        Extended thinking: Claude spends more time reasoning before responding
        Costs more tokens but produces better analysis for complex decisions
        """
        
        response = self.client.messages.create(
            model="claude-3-7-sonnet-20250219",  # Model with extended thinking
            max_tokens=16000,
            thinking={
                "type": "enabled",
                "budget_tokens": budget_tokens
            },
            messages=self.conversation_history + [
                {"role": "user", "content": question}
            ]
        )
        
        # Extract thinking and response
        thinking_text = ""
        response_text = ""
        
        for block in response.content:
            if block.type == "thinking":
                thinking_text = block.thinking
            elif block.type == "text":
                response_text = block.text
        
        return {
            "thinking": thinking_text,
            "response": response_text,
            "usage": {
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens
            }
        }
    
    def _summarize_board(self, messages: list[Message]) -> str:
        """Create a summary of SwarmBook state"""
        if not messages:
            return "No messages on the board yet."
        
        summary_lines = []
        for msg in messages[-5:]:  # Last 5 messages
            summary_lines.append(
                f"- {msg.agent_name}: {msg.content[:100]}..."
            )
        
        return "\n".join(summary_lines)
    
    def clear_history(self):
        """Clear conversation history for a fresh start"""
        self.conversation_history = []
    
    def get_conversation(self) -> list:
        """Export full conversation history"""
        return self.conversation_history
