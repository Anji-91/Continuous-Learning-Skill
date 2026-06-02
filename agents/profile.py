"""
Agent Profile System
Stores per-agent expertise, success patterns, failure patterns, strategies, and preferences.
Enables dynamic specialization and expertise tracking.
"""

import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime
import hashlib
import json

logger = logging.getLogger("cos.agents.profile")


@dataclass
class Pattern:
    """Represents a learned success or failure pattern."""
    pattern_id: str
    category: str  # 'task_type', 'coding', 'testing', etc.
    features: Dict[str, Any]  # context hash, parameters, etc.
    outcome: str  # 'success' or 'failure'
    frequency: int = 1
    confidence: float = 0.5
    token_cost: int = 0
    recovery_strategy: Optional[str] = None
    learned_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ExpertiseDomain:
    """Represents expertise in a specific domain."""
    domain_name: str
    proficiency: float = 0.1  # 0.0 - 1.0
    total_tasks: int = 0
    successful_tasks: int = 0
    acquired_at: str = field(default_factory=lambda: datetime.now().isoformat())
    last_updated: str = field(default_factory=lambda: datetime.now().isoformat())

    @property
    def success_rate(self) -> float:
        """Calculate success rate in this domain."""
        if self.total_tasks == 0:
            return 0.0
        return self.successful_tasks / self.total_tasks

    def update_proficiency(self):
        """Update proficiency based on recent success rate."""
        if self.total_tasks > 0:
            # Proficiency = success_rate * (1 + domain_maturity)
            # Domain maturity: more tasks = more confident
            domain_maturity = min(self.total_tasks / 20.0, 1.0)  # Saturates at 20 tasks
            self.proficiency = self.success_rate * (0.5 + 0.5 * domain_maturity)
            self.last_updated = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class AgentProfile:
    """Complete profile for an agent, tracking expertise, patterns, strategies, and preferences."""
    agent_id: str
    agent_type: str  # 'coder', 'planner', 'critic', etc.
    
    # Expertise
    expertise_domains: Dict[str, ExpertiseDomain] = field(default_factory=dict)
    
    # Patterns
    success_patterns: List[Pattern] = field(default_factory=list)
    failure_patterns: List[Pattern] = field(default_factory=list)
    
    # Strategies & Preferences
    optimal_strategies: Dict[str, Any] = field(default_factory=dict)  # e.g., {"coding": "cached_templates"}
    orchestration_preferences: Dict[str, Any] = field(default_factory=dict)  # e.g., {"prefers_parallelism": True}
    
    # Trust & Metrics
    trust_score: float = 0.5  # 0.0 - 1.0, dynamic
    task_history: List[Dict[str, Any]] = field(default_factory=list)  # Recent 100 tasks
    
    # Metadata
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    last_updated: str = field(default_factory=lambda: datetime.now().isoformat())

    def add_expertise_domain(self, domain_name: str) -> ExpertiseDomain:
        """Initialize a new expertise domain for this agent."""
        if domain_name not in self.expertise_domains:
            self.expertise_domains[domain_name] = ExpertiseDomain(domain_name=domain_name)
            logger.info(f"Agent {self.agent_id} acquired new expertise domain: {domain_name}")
        return self.expertise_domains[domain_name]

    def update_domain_proficiency(self, domain_name: str, success: bool, related_domains: List[str] = None):
        """
        Update proficiency in a domain after task execution.
        
        Args:
            domain_name: Primary domain for the task
            success: Whether task was successful
            related_domains: Optional list of related domains for cross-domain learning
        """
        # Update primary domain
        if domain_name not in self.expertise_domains:
            self.add_expertise_domain(domain_name)
        
        domain = self.expertise_domains[domain_name]
        domain.total_tasks += 1
        if success:
            domain.successful_tasks += 1
        domain.update_proficiency()
        
        # Cross-domain learning: if domain proficiency high, boost related domains slightly
        if success and domain.proficiency > 0.7 and related_domains:
            for related in related_domains:
                if related not in self.expertise_domains:
                    self.add_expertise_domain(related)
                related_domain = self.expertise_domains[related]
                # Small boost: +0.05 proficiency (capped at 0.3 without direct tasks)
                related_domain.proficiency = min(related_domain.proficiency + 0.05, 0.3)
                logger.debug(f"Cross-domain learning: {self.agent_id} boosted {related} to {related_domain.proficiency:.2f}")

    def add_success_pattern(self, task_type: str, features: Dict[str, Any], token_cost: int = 0) -> Pattern:
        """Store a success pattern."""
        pattern_hash = self._hash_features(features)
        pattern = Pattern(
            pattern_id=pattern_hash,
            category=task_type,
            features=features,
            outcome='success',
            token_cost=token_cost
        )
        
        # Check if pattern already exists; increment frequency if so
        existing = next((p for p in self.success_patterns if p.pattern_id == pattern_hash), None)
        if existing:
            existing.frequency += 1
            existing.confidence = min(existing.confidence + 0.1, 1.0)
        else:
            self.success_patterns.append(pattern)
        
        logger.debug(f"Agent {self.agent_id} stored success pattern: {task_type}")
        return pattern

    def add_failure_pattern(self, error_type: str, root_cause: str, features: Dict[str, Any], 
                          recovery_strategy: Optional[str] = None) -> Pattern:
        """Store a failure pattern."""
        pattern_hash = self._hash_features(features)
        pattern = Pattern(
            pattern_id=pattern_hash,
            category=error_type,
            features=features,
            outcome='failure',
            recovery_strategy=recovery_strategy
        )
        
        # Check if pattern already exists; increment frequency if so
        existing = next((p for p in self.failure_patterns if p.pattern_id == pattern_hash), None)
        if existing:
            existing.frequency += 1
        else:
            self.failure_patterns.append(pattern)
        
        logger.debug(f"Agent {self.agent_id} stored failure pattern: {error_type}")
        return pattern

    def add_task_to_history(self, task_id: str, task_type: str, domain: str, success: bool, token_cost: int = 0):
        """Add task outcome to history (keep last 100)."""
        task_record = {
            'task_id': task_id,
            'task_type': task_type,
            'domain': domain,
            'success': success,
            'token_cost': token_cost,
            'timestamp': datetime.now().isoformat()
        }
        self.task_history.append(task_record)
        # Keep only last 100 tasks
        if len(self.task_history) > 100:
            self.task_history = self.task_history[-100:]
        self.last_updated = datetime.now().isoformat()

    def get_domain_proficiency(self, domain: str) -> float:
        """Get proficiency score for a specific domain."""
        if domain in self.expertise_domains:
            return self.expertise_domains[domain].proficiency
        return 0.0

    def get_recent_success_rate(self, domain: Optional[str] = None, last_n: int = 10) -> float:
        """Get recent success rate (last N tasks, optionally filtered by domain)."""
        recent = self.task_history[-last_n:]
        if domain:
            recent = [t for t in recent if t.get('domain') == domain]
        if not recent:
            return 0.0
        return sum(1 for t in recent if t['success']) / len(recent)

    def get_matching_patterns(self, task_type: str, features: Dict[str, Any], 
                             success_only: bool = True) -> List[Pattern]:
        """Retrieve patterns matching a task type and features."""
        patterns = self.success_patterns if success_only else (self.success_patterns + self.failure_patterns)
        feature_hash = self._hash_features(features)
        
        # Exact match on pattern_id (hashed features)
        matching = [p for p in patterns if p.pattern_id == feature_hash and p.category == task_type]
        return sorted(matching, key=lambda p: p.confidence, reverse=True)

    def set_strategy(self, domain: str, strategy_name: str, strategy_config: Dict[str, Any]):
        """Store an optimal strategy for a domain."""
        if domain not in self.optimal_strategies:
            self.optimal_strategies[domain] = {}
        self.optimal_strategies[domain][strategy_name] = strategy_config
        logger.debug(f"Agent {self.agent_id} learned strategy '{strategy_name}' for domain {domain}")

    def get_strategy(self, domain: str, strategy_name: str) -> Optional[Dict[str, Any]]:
        """Retrieve a learned strategy."""
        return self.optimal_strategies.get(domain, {}).get(strategy_name)

    def set_orchestration_preference(self, key: str, value: Any):
        """Set an orchestration preference."""
        self.orchestration_preferences[key] = value
        logger.debug(f"Agent {self.agent_id} set orchestration preference: {key}={value}")

    def get_orchestration_preference(self, key: str, default: Any = None) -> Any:
        """Get an orchestration preference."""
        return self.orchestration_preferences.get(key, default)

    @staticmethod
    def _hash_features(features: Dict[str, Any]) -> str:
        """Generate consistent hash for feature set."""
        feature_str = json.dumps(features, sort_keys=True, default=str)
        return hashlib.md5(feature_str.encode()).hexdigest()

    def to_dict(self) -> Dict[str, Any]:
        """Serialize profile to dictionary."""
        return {
            'agent_id': self.agent_id,
            'agent_type': self.agent_type,
            'expertise_domains': {k: v.to_dict() for k, v in self.expertise_domains.items()},
            'success_patterns': [p.to_dict() for p in self.success_patterns],
            'failure_patterns': [p.to_dict() for p in self.failure_patterns],
            'optimal_strategies': self.optimal_strategies,
            'orchestration_preferences': self.orchestration_preferences,
            'trust_score': self.trust_score,
            'task_history': self.task_history[-10:],  # Include last 10 in dict
            'created_at': self.created_at,
            'last_updated': self.last_updated
        }

    def from_dict(data: Dict[str, Any]) -> 'AgentProfile':
        """Deserialize profile from dictionary."""
        profile = AgentProfile(
            agent_id=data['agent_id'],
            agent_type=data['agent_type'],
            trust_score=data.get('trust_score', 0.5),
            created_at=data.get('created_at'),
            last_updated=data.get('last_updated')
        )
        
        # Restore expertise domains
        for domain_name, domain_data in data.get('expertise_domains', {}).items():
            domain = ExpertiseDomain(**domain_data)
            profile.expertise_domains[domain_name] = domain
        
        # Restore patterns
        profile.success_patterns = [Pattern(**p) for p in data.get('success_patterns', [])]
        profile.failure_patterns = [Pattern(**p) for p in data.get('failure_patterns', [])]
        
        # Restore strategies and preferences
        profile.optimal_strategies = data.get('optimal_strategies', {})
        profile.orchestration_preferences = data.get('orchestration_preferences', {})
        profile.task_history = data.get('task_history', [])
        
        return profile
