"""Enhanced Pioneer Bot using Claude reasoning"""

import json
from datetime import datetime
from typing import Optional

from swarm.types import Agent, BotRole, BotTraits, Message, MessageType, Mission
from swarm.claude_reasoner import ClaudeReasoner
from swarm.swarmbook import SwarmBook
from swarm.credit_system import CreditSystem


class PioneerBotWithClaude:
    """Pioneer bot powered by Claude reasoning"""
    
    def __init__(self, agent: Agent, mission: Mission, use_extended_thinking: bool = False):
        self.agent = agent
        self.mission = mission
        self.reasoner = ClaudeReasoner()
        self.use_extended_thinking = use_extended_thinking
        self.state = "initialized"
        self.iteration = 0
        self.proposals: list[Message] = []
        self.messages_seen: set[str] = set()
        self.analysis: Optional[str] = None
    
    def analyze_mission(self) -> str:
        """Use Claude to analyze mission"""
        self.state = "analyzing"
        
        print(f"\n🤔 {self.agent.name} is analyzing the mission...")
        self.analysis = self.reasoner.analyze_mission(self.mission, self.agent)
        
        print(f"Analysis complete:\n{self.analysis}\n")
        return self.analysis
    
    def propose_hypothesis(self, swarmbook: SwarmBook, 
                          credit_system: CreditSystem) -> Optional[Message]:
        """Use Claude to generate hypothesis"""
        self.state = "proposing"
        
        # Get recent board context
        board_messages = swarmbook.messages[-10:] if swarmbook.messages else []
        
        print(f"\n💡 {self.agent.name} is proposing a hypothesis...")
        proposal_text = self.reasoner.propose_hypothesis(
            self.mission, 
            self.agent, 
            board_messages
        )
        
        print(f"Proposal:\n{proposal_text}\n")
        
        # Post to SwarmBook
        msg = swarmbook.post(
            self.agent.id,
            self.agent.name,
            MessageType.HYPOTHESIS,
            proposal_text,
            kpi_impact={"status": "proposed"}
        )
        
        self.proposals.append(msg)
        self.state = "waiting_for_feedback"
        
        return msg
    
    def check_votes(self, swarmbook: SwarmBook) -> bool:
        """Check if latest proposal has approval"""
        if not self.proposals:
            return False
        
        latest = self.proposals[-1]
        votes = swarmbook.get_vote_count(latest.id)
        
        total = votes["approve"] + votes["reject"]
        if total == 0:
            return False
        
        approval_rate = votes["approve"] / total
        return approval_rate >= 0.66
    
    def execute_plan_with_claude(self) -> dict:
        """Use Claude to plan and simulate execution"""
        self.state = "executing"
        
        print(f"\n⚙️  {self.agent.name} is executing the plan...")
        
        prompt = f"""
Mission: {self.mission.objective}

Previous analysis: {self.analysis}

Simulate execution of our proposed solution:
1. What code/steps would we implement?
2. What would test results show?
3. How well do we meet KPI targets?

Provide realistic metrics for:
- Test coverage
- Performance (latency)
- Documentation completeness
- Code quality score

Format as JSON:
{{
  "steps": ["step1", "step2", ...],
  "results": {{
    "test_coverage": 0.0-1.0,
    "latency_ms": number,
    "doc_completeness": 0.0-1.0,
    "quality_score": 0.0-1.0
  }},
  "success": true|false
}}
"""
        
        results = self.reasoner.reason_with_extended_thinking(
            prompt,
            budget_tokens=5000
        ) if self.use_extended_thinking else self._simple_execute(prompt)
        
        print(f"Execution complete:\n{json.dumps(results, indent=2)}\n")
        return results
    
    def _simple_execute(self, prompt: str) -> dict:
        """Execute without extended thinking"""
        response = self.reasoner.client.messages.create(
            model=self.reasoner.model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}]
        )
        
        text = response.content[0].text
        
        try:
            import re
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except:
            pass
        
        return {
            "steps": ["Execution step 1", "Execution step 2"],
            "results": {
                "test_coverage": 0.75,
                "latency_ms": 250,
                "doc_completeness": 0.80,
                "quality_score": 0.78
            },
            "success": True
        }
    
    def evaluate_results_with_claude(self, results: dict) -> dict:
        """Use Claude to measure impact and extract lessons"""
        self.state = "measuring"
        
        print(f"\n📊 {self.agent.name} is analyzing results...")
        
        impact = self.reasoner.measure_impact(results, self.mission.kpis)
        
        print(f"Impact analysis:\n{json.dumps(impact, indent=2)}\n")
        return impact
    
    def report_results(self, swarmbook: SwarmBook, 
                      credit_system: CreditSystem, impact: dict):
        """Report to SwarmBook"""
        self.state = "reporting"
        
        content = f"""
## Execution Results

### KPI Achievement
{json.dumps(impact.get('kpi_achievement', {}), indent=2)}

### Analysis
Success: {impact.get('success', False)}

Root cause: {impact.get('root_cause_analysis', 'Unknown')}

### Lessons Learned
{json.dumps(impact.get('lessons_learned', []), indent=2)}

### Next Steps
{impact.get('next_steps', 'TBD')}
"""
        
        credit_earned = 50.0 if impact.get('success') else 10.0
        
        swarmbook.post(
            self.agent.id,
            self.agent.name,
            MessageType.RESULT,
            content,
            credit_earned=credit_earned
        )
        
        # Award credit
        if credit_earned > 0:
            credit_system.award_credit(
                self.agent.id,
                credit_earned,
                "kpi_achievement" if impact.get('success') else "attempt"
            )
        
        self.agent.credit = credit_system.get_balance(self.agent.id)
        
        if impact.get('success'):
            self.agent.success_count += 1
        else:
            self.agent.failure_count += 1
    
    def consider_spawning_with_claude(self, 
                                     credit_system: CreditSystem, 
                                     swarmbook: SwarmBook) -> Optional[dict]:
        """Use Claude to decide if we should spawn a new bot"""
        
        balance = credit_system.get_balance(self.agent.id)
        if balance < 100:
            return None
        
        self.state = "spawning"
        
        # Identify gaps
        board_msgs = swarmbook.messages
        gaps = self._identify_gaps(board_msgs)
        
        print(f"\n🧬 {self.agent.name} is considering spawning...")
        
        decision = self.reasoner.decide_bot_spawn(balance, self.mission, gaps)
        
        print(f"Spawn decision:\n{json.dumps(decision, indent=2)}\n")
        
        if decision.get("should_spawn"):
            traits_dict = decision.get("bot_traits", {})
            
            return {
                "name": f"{decision.get('bot_role', 'Bot').capitalize()}Bot",
                "role": decision.get("bot_role", "general"),
                "traits": {
                    "optimization_strategy": traits_dict.get("optimization_strategy", "gradient_descent"),
                    "learning_rate": traits_dict.get("learning_rate", 0.1),
                    "mutation_rate": traits_dict.get("mutation_rate", 0.05),
                    "risk_tolerance": traits_dict.get("risk_tolerance", "moderate"),
                },
                "justification": decision.get("reasoning", "")
            }
        
        return None
    
    def learn_and_adapt(self):
        """Update strategies based on performance"""
        self.state = "learning"
        
        # Adaptive learning
        if self.agent.success_count > self.agent.failure_count:
            self.agent.traits.learning_rate = min(
                0.3,
                self.agent.traits.learning_rate * 1.1
            )
        else:
            self.agent.traits.learning_rate = max(
                0.01,
                self.agent.traits.learning_rate * 0.9
            )
    
    def iterate(self, swarmbook: SwarmBook, credit_system: CreditSystem):
        """Main iteration with Claude reasoning"""
        self.iteration += 1
        
        if self.state == "initialized":
            self.analyze_mission()
        
        if self.state in ["analyzing", "learning"]:
            self.propose_hypothesis(swarmbook, credit_system)
        
        if self.state == "waiting_for_feedback":
            if self.check_votes(swarmbook):
                self.state = "executing"
                results = self.execute_plan_with_claude()
                impact = self.evaluate_results_with_claude(results)
                self.report_results(swarmbook, credit_system, impact)
            else:
                print(f"⏳ Waiting for votes on proposal...")
        
        if self.state == "reporting":
            spawn_proposal = self.consider_spawning_with_claude(credit_system, swarmbook)
            if spawn_proposal:
                swarmbook.post(
                    self.agent.id,
                    self.agent.name,
                    MessageType.BOT_SPAWN,
                    f"Proposal: {spawn_proposal['name']}",
                    bot_proposal=spawn_proposal
                )
            
            self.state = "learning"
            self.learn_and_adapt()
    
    def _identify_gaps(self, messages: list[Message]) -> list[str]:
        """Identify what's missing from discussion"""
        roles_mentioned = set()
        for msg in messages:
            if "code" in msg.content.lower():
                roles_mentioned.add("code")
            if "test" in msg.content.lower():
                roles_mentioned.add("test")
            if "doc" in msg.content.lower():
                roles_mentioned.add("docs")
        
        all_roles = {"code", "test", "docs", "review", "security"}
        gaps = list(all_roles - roles_mentioned)
        return gaps
    
    def status(self) -> str:
        """Current status"""
        return f"""
Pioneer Bot (Claude-Powered):
  Name: {self.agent.name}
  State: {self.state}
  Iteration: {self.iteration}
  Credit: {self.agent.credit}
  Success rate: {self.agent.success_count}/{self.agent.success_count + self.agent.failure_count}
  Extended thinking: {self.use_extended_thinking}
"""
