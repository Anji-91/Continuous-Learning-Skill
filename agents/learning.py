"""
Learning & Adaptation Loop
Analyzes task outcomes to identify patterns, detect regressions, and suggest improvements.
Enables autonomous system self-improvement without human intervention.
"""

import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
from collections import defaultdict

logger = logging.getLogger("cos.agents.learning")


class LearningSystem:
    """
    Analyzes agent performance trends and suggests adaptations.
    Runs periodically (daily/weekly) to optimize system operation.
    """
    
    def __init__(self, analysis_window_hours: int = 24):
        """
        Initialize learning system.
        
        Args:
            analysis_window_hours: Window of task history to analyze
        """
        self.analysis_window_hours = analysis_window_hours
        self.insights_history: List[Dict] = []
        
        logger.info(f"LearningSystem initialized with {analysis_window_hours}h analysis window")
    
    async def analyze_agent_performance(self, agents: Dict[str, any],
                                       memory_manager) -> Dict[str, any]:
        """
        Analyze performance of all agents and identify issues.
        
        Args:
            agents: Dict[agent_id -> agent_object]
            memory_manager: Memory manager for task history
        
        Returns:
            Dict with findings and recommendations
        """
        cutoff_time = datetime.now() - timedelta(hours=self.analysis_window_hours)
        findings = {
            'analysis_time': datetime.now().isoformat(),
            'agents_analyzed': len(agents),
            'stuck_agents': [],
            'improving_agents': [],
            'domain_regressions': [],
            'retraining_recommendations': [],
            'resource_rebalance_suggestions': [],
            'strategy_adaptations': []
        }
        
        for agent_id, agent in agents.items():
            if not hasattr(agent, 'profile'):
                continue
            
            profile = agent.profile
            
            # Analyze recent task history
            recent_tasks = [
                t for t in profile.task_history
                if datetime.fromisoformat(t['timestamp']) > cutoff_time
            ]
            
            if not recent_tasks:
                continue
            
            # 1. Check for stuck agents (repeated failures)
            failure_streak = self._check_failure_streak(profile, recent_tasks)
            if failure_streak > 2:
                findings['stuck_agents'].append({
                    'agent_id': agent_id,
                    'agent_type': agent.agent_type if hasattr(agent, 'agent_type') else 'unknown',
                    'failure_streak': failure_streak,
                    'recommendation': 'escalate_to_human_review'
                })
                logger.warning(f"Agent {agent_id} has failure streak: {failure_streak}")
            
            # 2. Check for improving agents
            improvement = self._detect_improvement(profile, recent_tasks)
            if improvement > 0.15:
                findings['improving_agents'].append({
                    'agent_id': agent_id,
                    'improvement_rate': improvement,
                    'recommendation': 'increase_task_allocation'
                })
            
            # 3. Detect domain regressions
            regressions = self._detect_domain_regressions(profile, recent_tasks)
            if regressions:
                findings['domain_regressions'].extend([
                    {
                        'agent_id': agent_id,
                        'domain': domain,
                        'previous_proficiency': prof_delta[0],
                        'current_proficiency': prof_delta[1],
                        'regression': prof_delta[1] - prof_delta[0]
                    }
                    for domain, prof_delta in regressions
                ])
            
            # 4. Recommend retraining
            struggling_domains = self._identify_struggling_domains(profile)
            if struggling_domains:
                findings['retraining_recommendations'].append({
                    'agent_id': agent_id,
                    'domains': struggling_domains,
                    'recommendation': 'allocate_retraining_tasks'
                })
            
            # 5. Resource rebalancing
            if profile.get_recent_success_rate() > 0.85:
                findings['resource_rebalance_suggestions'].append({
                    'agent_id': agent_id,
                    'action': 'increase_token_budget',
                    'reason': 'high_success_rate',
                    'suggested_increase_pct': 15
                })
            elif profile.get_recent_success_rate() < 0.50:
                findings['resource_rebalance_suggestions'].append({
                    'agent_id': agent_id,
                    'action': 'decrease_task_allocation',
                    'reason': 'low_success_rate'
                })
        
        # Store insights
        self.insights_history.append(findings)
        
        logger.info(f"Learning analysis complete: {len(findings['stuck_agents'])} stuck agents, "
                   f"{len(findings['improving_agents'])} improving agents")
        
        return findings
    
    async def apply_adaptations(self, agents: Dict[str, any],
                               auction_system, findings: Dict) -> bool:
        """
        Apply recommended adaptations to system.
        
        Args:
            agents: Dict of agents
            auction_system: Resource auction system
            findings: Findings from analyze_agent_performance()
        
        Returns:
            True if adaptations applied
        """
        try:
            # 1. Rebalance token budgets
            for suggestion in findings.get('resource_rebalance_suggestions', []):
                agent_id = suggestion['agent_id']
                if agent_id not in agents:
                    continue
                
                if suggestion['action'] == 'increase_token_budget':
                    increase = int(4096 * (suggestion.get('suggested_increase_pct', 15) / 100))
                    # Would implement in token tracking system
                    logger.info(f"Increasing token budget for {agent_id} by {increase}")
                
                elif suggestion['action'] == 'decrease_task_allocation':
                    logger.info(f"Decreasing task allocation for {agent_id}")
            
            # 2. Flag agents for retraining
            for rec in findings.get('retraining_recommendations', []):
                agent_id = rec['agent_id']
                domains = rec['domains']
                logger.warning(f"Agent {agent_id} needs retraining in: {', '.join(domains)}")
            
            # 3. Alert on stuck agents
            for stuck in findings.get('stuck_agents', []):
                agent_id = stuck['agent_id']
                logger.error(f"ALERT: Agent {agent_id} is stuck (failure streak: {stuck['failure_streak']})")
                # Would create ticket for human review
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to apply adaptations: {e}")
            return False
    
    def get_learning_insights(self, limit: int = 5) -> List[Dict]:
        """Get recent learning insights."""
        return self.insights_history[-limit:]
    
    def get_learning_summary(self) -> Dict:
        """Get summary of learning activities."""
        if not self.insights_history:
            return {'total_analyses': 0}
        
        latest = self.insights_history[-1]
        
        return {
            'total_analyses': len(self.insights_history),
            'last_analysis': latest['analysis_time'],
            'agents_with_issues': len(latest['stuck_agents']),
            'agents_improving': len(latest['improving_agents']),
            'domains_regressing': len(latest['domain_regressions']),
            'retraining_recommended': len(latest['retraining_recommendations'])
        }
    
    # ============ Private Analysis Methods ============
    
    def _check_failure_streak(self, profile, recent_tasks: List[Dict]) -> int:
        """Count consecutive failures in recent tasks."""
        streak = 0
        
        for task in reversed(recent_tasks):
            if not task.get('success', False):
                streak += 1
            else:
                break
        
        return streak
    
    def _detect_improvement(self, profile, recent_tasks: List[Dict]) -> float:
        """
        Detect improvement trend.
        
        Returns:
            Rate of improvement (0.0-1.0)
        """
        if len(recent_tasks) < 5:
            return 0.0
        
        # Split into first and second half
        mid = len(recent_tasks) // 2
        first_half = [t['success'] for t in recent_tasks[:mid]]
        second_half = [t['success'] for t in recent_tasks[mid:]]
        
        first_rate = sum(first_half) / len(first_half) if first_half else 0.0
        second_rate = sum(second_half) / len(second_half) if second_half else 0.0
        
        improvement = second_rate - first_rate
        return max(0.0, improvement)
    
    def _detect_domain_regressions(self, profile,
                                  recent_tasks: List[Dict]) -> List[Tuple[str, Tuple[float, float]]]:
        """
        Detect domains where proficiency has decreased.
        
        Returns:
            List of (domain_name, (prev_prof, current_prof)) tuples
        """
        regressions = []
        domain_tasks = defaultdict(list)
        
        # Group tasks by domain
        for task in recent_tasks:
            domain = task.get('domain', 'general')
            domain_tasks[domain].append(task.get('success', False))
        
        # Check each domain
        for domain in profile.expertise_domains:
            if domain not in domain_tasks:
                continue
            
            recent_success_rate = sum(domain_tasks[domain]) / len(domain_tasks[domain])
            previous_prof = profile.expertise_domains[domain].proficiency
            
            # If success rate is significantly lower than proficiency, that's a regression
            if recent_success_rate < previous_prof - 0.15:
                regressions.append((domain, (previous_prof, recent_success_rate)))
        
        return regressions
    
    def _identify_struggling_domains(self, profile, threshold: float = 0.40) -> List[str]:
        """Identify domains where agent has <40% success rate."""
        struggling = []
        
        for domain_name, domain in profile.expertise_domains.items():
            if domain.proficiency < threshold and domain.total_tasks > 5:
                struggling.append(domain_name)
        
        return struggling


# Global singleton
_learning_system_instance: Optional[LearningSystem] = None


def get_learning_system(analysis_window_hours: int = 24) -> LearningSystem:
    """Get or create global LearningSystem instance."""
    global _learning_system_instance
    if _learning_system_instance is None:
        _learning_system_instance = LearningSystem(analysis_window_hours)
    return _learning_system_instance
