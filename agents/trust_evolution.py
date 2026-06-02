"""
Trust Evolution System
Manages dynamic trust score updates based on agent performance.
Trust evolves asymptotically toward 1.0 on success, decays on failure with recovery bonuses.
"""

import logging
from typing import Dict, Tuple, Optional
from datetime import datetime, timedelta
import asyncio

logger = logging.getLogger("cos.agents.trust_evolution")


class TrustEvaluator:
    """
    Evaluates and updates agent trust scores based on task outcomes.
    Implements exponential convergence to high trust on success, controlled decay on failure.
    """
    
    # Configuration constants
    SUCCESS_WEIGHT = 0.15  # How much trust increases toward 1.0 per success
    FAILURE_WEIGHT = 0.20  # How much trust decreases per failure
    RECOVERY_BONUS = 0.05  # Bonus if agent recovers from own mistake
    DOMAIN_BOOST = 0.10   # Trust increase for tasks in high-proficiency domain
    MIN_TRUST = 0.1       # Floor for trust (don't let it go to zero)
    MAX_TRUST = 1.0       # Ceiling for trust
    
    def __init__(self, memory_manager=None):
        """
        Initialize TrustEvaluator.
        
        Args:
            memory_manager: Optional reference to memory manager for persistence
        """
        self.memory_manager = memory_manager
        self.trust_history: Dict[str, list] = {}  # agent_id -> [(timestamp, trust_score)]
        self.failure_recovery_tracking: Dict[str, list] = {}  # agent_id -> [recent_failures]

    def update_trust(self, agent_id: str, task_result: Dict, profile=None) -> Tuple[float, Dict]:
        """
        Update trust score for an agent based on task result.
        
        Args:
            agent_id: Unique agent identifier
            task_result: Dict with keys: 'success' (bool), 'error_type' (optional), 
                        'domain' (optional), 'recovery_applied' (optional)
            profile: Optional AgentProfile object for domain context
        
        Returns:
            Tuple of (new_trust_score, update_details)
        """
        success = task_result.get('success', False)
        error_type = task_result.get('error_type')
        domain = task_result.get('domain')
        recovery_applied = task_result.get('recovery_applied', False)
        
        if profile is None:
            current_trust = 0.5
        else:
            current_trust = profile.trust_score
        
        # Calculate trust delta
        trust_delta = 0.0
        reasons = []
        
        if success:
            # On success: asymptotic convergence toward 1.0
            # Formula: trust += (1 - trust) * weight
            # This ensures: low trust gains more, high trust gains less, approaches 1.0
            trust_delta = (self.MAX_TRUST - current_trust) * self.SUCCESS_WEIGHT
            reasons.append(f"success_convergence: +{trust_delta:.4f}")
            
            # Domain boost: if task in high-proficiency domain, add bonus
            if profile and domain:
                domain_proficiency = profile.get_domain_proficiency(domain)
                if domain_proficiency > 0.7:
                    domain_bonus = self.DOMAIN_BOOST * (domain_proficiency - 0.5)
                    trust_delta += domain_bonus
                    reasons.append(f"domain_boost ({domain}: {domain_proficiency:.2f}): +{domain_bonus:.4f}")
        
        else:
            # On failure: controlled decay with context
            base_decay = self.FAILURE_WEIGHT * (current_trust - self.MIN_TRUST)
            trust_delta = -base_decay
            reasons.append(f"failure_decay: {trust_delta:.4f}")
            
            # Recovery penalty reduction: if error is self-induced (agent can fix), less penalty
            if error_type:
                self.failure_recovery_tracking.setdefault(agent_id, []).append({
                    'error_type': error_type,
                    'timestamp': datetime.now(),
                    'recovered': recovery_applied
                })
            
            # If recovery applied, give small bonus back
            if recovery_applied:
                recovery_bonus = self.RECOVERY_BONUS
                trust_delta += recovery_bonus
                reasons.append(f"recovery_bonus: +{recovery_bonus:.4f}")
                
                # Clear old failures for this error type (agent learned)
                self._prune_failure_memory(agent_id, error_type)
            
            # Repeated failures: if same error type in recent history, harsher penalty
            if error_type:
                recent_same_errors = sum(
                    1 for f in self.failure_recovery_tracking.get(agent_id, [])
                    if f['error_type'] == error_type and 
                       (datetime.now() - f['timestamp']) < timedelta(hours=1)
                )
                if recent_same_errors > 2:
                    repeat_penalty = 0.05
                    trust_delta -= repeat_penalty
                    reasons.append(f"repeat_error_penalty: -{repeat_penalty:.4f}")
        
        # Apply delta with bounds
        new_trust = max(self.MIN_TRUST, min(self.MAX_TRUST, current_trust + trust_delta))
        
        # Record in history
        if agent_id not in self.trust_history:
            self.trust_history[agent_id] = []
        self.trust_history[agent_id].append((datetime.now(), new_trust))
        # Keep last 1000 entries
        if len(self.trust_history[agent_id]) > 1000:
            self.trust_history[agent_id] = self.trust_history[agent_id][-1000:]
        
        update_details = {
            'agent_id': agent_id,
            'previous_trust': current_trust,
            'new_trust': new_trust,
            'trust_delta': trust_delta,
            'success': success,
            'error_type': error_type,
            'domain': domain,
            'recovery_applied': recovery_applied,
            'reasons': reasons,
            'timestamp': datetime.now().isoformat()
        }
        
        logger.info(f"Trust update for {agent_id}: {current_trust:.3f} → {new_trust:.3f} "
                   f"(Δ {trust_delta:+.4f}) | {' | '.join(reasons)}")
        
        return new_trust, update_details

    def calculate_domain_proficiency(self, profile) -> Dict[str, float]:
        """
        Calculate proficiency scores per domain for an agent.
        
        Args:
            profile: AgentProfile object
        
        Returns:
            Dict[domain_name -> proficiency_score]
        """
        proficiencies = {}
        for domain_name, domain in profile.expertise_domains.items():
            proficiencies[domain_name] = domain.proficiency
        return proficiencies

    def get_trust_trend(self, agent_id: str, last_n: int = 10) -> Dict:
        """
        Analyze trust trend for an agent over recent history.
        
        Args:
            agent_id: Agent identifier
            last_n: Number of recent trust updates to analyze
        
        Returns:
            Dict with: 'trend' (up/stable/down), 'average', 'latest', 'volatility'
        """
        history = self.trust_history.get(agent_id, [])
        if not history:
            return {'trend': 'unknown', 'average': 0.5, 'latest': 0.5, 'volatility': 0.0}
        
        recent = history[-last_n:]
        trust_scores = [score for _, score in recent]
        
        if len(trust_scores) < 2:
            return {
                'trend': 'insufficient_data',
                'average': trust_scores[0] if trust_scores else 0.5,
                'latest': trust_scores[0] if trust_scores else 0.5,
                'volatility': 0.0
            }
        
        # Calculate metrics
        avg_trust = sum(trust_scores) / len(trust_scores)
        latest_trust = trust_scores[-1]
        
        # Trend: compare first half vs second half
        mid = len(trust_scores) // 2
        first_half_avg = sum(trust_scores[:mid]) / mid if mid > 0 else trust_scores[0]
        second_half_avg = sum(trust_scores[mid:]) / (len(trust_scores) - mid) if len(trust_scores) > mid else trust_scores[-1]
        
        if second_half_avg > first_half_avg + 0.05:
            trend = 'up'
        elif second_half_avg < first_half_avg - 0.05:
            trend = 'down'
        else:
            trend = 'stable'
        
        # Volatility: standard deviation
        mean = sum(trust_scores) / len(trust_scores)
        variance = sum((x - mean) ** 2 for x in trust_scores) / len(trust_scores)
        volatility = variance ** 0.5
        
        return {
            'trend': trend,
            'average': avg_trust,
            'latest': latest_trust,
            'volatility': volatility,
            'data_points': len(recent)
        }

    def recommend_domain_retraining(self, profile, threshold: float = 0.4) -> list:
        """
        Identify domains where agent performance is struggling.
        
        Args:
            profile: AgentProfile object
            threshold: Proficiency threshold below which retraining is recommended
        
        Returns:
            List of domain names needing retraining
        """
        struggling_domains = []
        for domain_name, domain in profile.expertise_domains.items():
            if domain.proficiency < threshold and domain.total_tasks > 5:
                struggling_domains.append(domain_name)
        return struggling_domains

    def _prune_failure_memory(self, agent_id: str, error_type: str):
        """Clear old failures of a specific type (agent learned the fix)."""
        if agent_id in self.failure_recovery_tracking:
            now = datetime.now()
            self.failure_recovery_tracking[agent_id] = [
                f for f in self.failure_recovery_tracking[agent_id]
                if not (f['error_type'] == error_type and f.get('recovered', False) and
                       (now - f['timestamp']) < timedelta(hours=2))
            ]

    async def persist_trust_scores(self, agents: Dict[str, any]):
        """
        Asynchronously persist updated trust scores to memory system.
        
        Args:
            agents: Dict of agent_id -> agent_object
        """
        if not self.memory_manager:
            return
        
        try:
            for agent_id, agent in agents.items():
                # This would call: memory_manager.store_agent_profile(agent_id, agent.profile)
                await self.memory_manager.store_agent_profile_async(agent_id, agent.profile)
            logger.debug(f"Persisted trust scores for {len(agents)} agents")
        except Exception as e:
            logger.error(f"Failed to persist trust scores: {e}")


# Global singleton
_trust_evaluator_instance: Optional[TrustEvaluator] = None


def get_trust_evaluator(memory_manager=None) -> TrustEvaluator:
    """Get or create global TrustEvaluator instance."""
    global _trust_evaluator_instance
    if _trust_evaluator_instance is None:
        _trust_evaluator_instance = TrustEvaluator(memory_manager)
    return _trust_evaluator_instance
