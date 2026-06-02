"""
Pattern Mining System
Extracts success and failure patterns from task execution history.
Enables agents to cache and reuse successful solutions, avoid known failure modes.
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import json

logger = logging.getLogger("cos.agents.pattern_mining")


class PatternExtractor:
    """
    Analyzes task results to extract and store reusable patterns.
    Patterns can be success heuristics or failure modes with recovery strategies.
    """
    
    def __init__(self, min_frequency_threshold: int = 2):
        """
        Initialize PatternExtractor.
        
        Args:
            min_frequency_threshold: Minimum occurrences before pattern is considered reliable
        """
        self.min_frequency_threshold = min_frequency_threshold
        self.pattern_cache: Dict[str, List[Dict]] = {}  # For quick analysis

    def extract_success_pattern(self, agent_profile, task_result: Dict) -> Optional[Dict]:
        """
        Extract success pattern from a successful task execution.
        
        Args:
            agent_profile: AgentProfile object for storage
            task_result: Dict with keys:
                - 'task_id': unique task identifier
                - 'task_type': category of task (e.g., 'coding', 'testing')
                - 'input': task input/parameters
                - 'output': execution output/result
                - 'domain': expertise domain used
                - 'token_cost': tokens consumed
                - 'duration_ms': execution time
                - 'tool_calls': which tools/methods were used
                - 'context_features': notable context (language, complexity, etc.)
        
        Returns:
            Stored Pattern object or None if pattern too simple to extract
        """
        if not task_result.get('success'):
            return None
        
        # Build feature signature
        features = self._build_feature_signature(
            task_type=task_result.get('task_type'),
            input_signature=self._signature(task_result.get('input')),
            context=task_result.get('context_features', {}),
            tools_used=task_result.get('tool_calls', [])
        )
        
        # Extract key insights
        insights = {
            'task_type': task_result.get('task_type'),
            'approach': self._infer_approach(task_result),
            'tools_used': task_result.get('tool_calls', []),
            'language': task_result.get('context_features', {}).get('language'),
            'complexity': task_result.get('context_features', {}).get('complexity'),
            'execution_time_ms': task_result.get('duration_ms'),
            'token_efficiency': task_result.get('token_cost', 0),
            'output_signature': self._signature(task_result.get('output'))
        }
        
        # Store pattern
        pattern = agent_profile.add_success_pattern(
            task_type=task_result.get('task_type'),
            features=features,
            token_cost=task_result.get('token_cost', 0)
        )
        
        # Augment with insights
        pattern.features['insights'] = insights
        
        logger.info(f"Extracted success pattern for {agent_profile.agent_id}: "
                   f"{task_result.get('task_type')} | "
                   f"Time: {insights['execution_time_ms']}ms | "
                   f"Tokens: {insights['token_efficiency']}")
        
        return pattern

    def extract_failure_pattern(self, agent_profile, failure_result: Dict, 
                               recovery_strategy: Optional[str] = None) -> Optional[Dict]:
        """
        Extract failure pattern from a failed task execution.
        
        Args:
            agent_profile: AgentProfile object for storage
            failure_result: Dict with keys:
                - 'task_id': unique task identifier
                - 'task_type': category of task
                - 'error_type': classification (e.g., 'syntax_error', 'timeout', 'assertion_failed')
                - 'error_message': error details
                - 'root_cause': inferred root cause (optional)
                - 'stacktrace': stack trace if available
                - 'context_features': context when failure occurred
                - 'input': original input that caused failure
            recovery_strategy: Optional description of fix applied (e.g., 'add_type_hints', 'increase_timeout')
        
        Returns:
            Stored Pattern object or None
        """
        if failure_result.get('success'):
            return None
        
        # Build feature signature for reproducible matching
        features = self._build_feature_signature(
            task_type=failure_result.get('task_type'),
            input_signature=self._signature(failure_result.get('input')),
            error_type=failure_result.get('error_type'),
            context=failure_result.get('context_features', {})
        )
        
        # Extract diagnostics
        diagnostics = {
            'error_type': failure_result.get('error_type'),
            'error_message': failure_result.get('error_message'),
            'root_cause': failure_result.get('root_cause', 'unknown'),
            'stacktrace': failure_result.get('stacktrace', ''),
            'input_signature': features.get('input_signature'),
            'recovery_strategy': recovery_strategy or 'manual_intervention_required'
        }
        
        # Store pattern
        pattern = agent_profile.add_failure_pattern(
            error_type=failure_result.get('error_type'),
            root_cause=failure_result.get('root_cause', 'unknown'),
            features=features,
            recovery_strategy=recovery_strategy
        )
        
        # Augment with diagnostics
        pattern.features['diagnostics'] = diagnostics
        
        logger.warning(f"Extracted failure pattern for {agent_profile.agent_id}: "
                      f"{failure_result.get('task_type')} | "
                      f"Error: {failure_result.get('error_type')} | "
                      f"Recovery: {recovery_strategy}")
        
        return pattern

    def find_applicable_patterns(self, agent_profile, task_intent: Dict, 
                                success_only: bool = True, min_confidence: float = 0.6) -> List[Dict]:
        """
        Find stored patterns applicable to a new task intent.
        
        Args:
            agent_profile: AgentProfile object
            task_intent: Dict describing the new task:
                - 'task_type': task category
                - 'input': task input/parameters
                - 'context_features': context details
            success_only: Only return success patterns (vs. including failure modes)
            min_confidence: Minimum pattern confidence to return
        
        Returns:
            List of applicable patterns, sorted by relevance/confidence
        """
        # Build intent feature signature
        intent_features = self._build_feature_signature(
            task_type=task_intent.get('task_type'),
            input_signature=self._signature(task_intent.get('input')),
            context=task_intent.get('context_features', {})
        )
        
        # Search patterns
        search_patterns = agent_profile.success_patterns if success_only else \
                         (agent_profile.success_patterns + agent_profile.failure_patterns)
        
        applicable = []
        for pattern in search_patterns:
            # Simple matching: compare task_type and input signature
            if pattern.category != task_intent.get('task_type'):
                continue
            
            if pattern.features.get('input_signature') != intent_features.get('input_signature'):
                continue
            
            if pattern.confidence >= min_confidence and pattern.frequency >= self.min_frequency_threshold:
                applicable.append({
                    'pattern': pattern,
                    'confidence': pattern.confidence,
                    'frequency': pattern.frequency,
                    'insights': pattern.features.get('insights'),
                    'cached_output': pattern.features.get('cached_output')
                })
        
        # Sort by confidence, then frequency
        applicable.sort(key=lambda x: (x['confidence'], x['frequency']), reverse=True)
        
        if applicable:
            logger.debug(f"Found {len(applicable)} applicable patterns for "
                        f"{task_intent.get('task_type')} on agent {agent_profile.agent_id}")
        
        return applicable

    def recommend_reflex_strategy(self, agent_profile, task_intent: Dict) -> Optional[Dict]:
        """
        Recommend a cached reflex (fast) execution strategy for a task.
        Returns cached output if high-confidence pattern found.
        
        Args:
            agent_profile: AgentProfile object
            task_intent: Task description
        
        Returns:
            Dict with 'cached_solution', 'confidence', 'source_task_id' or None
        """
        applicable = self.find_applicable_patterns(agent_profile, task_intent, 
                                                   success_only=True, min_confidence=0.8)
        
        if not applicable:
            return None
        
        best_pattern_info = applicable[0]
        pattern = best_pattern_info['pattern']
        
        return {
            'cached_solution': pattern.features.get('cached_output'),
            'confidence': best_pattern_info['confidence'],
            'frequency': best_pattern_info['frequency'],
            'execution_time_estimate_ms': pattern.features.get('insights', {}).get('execution_time_ms'),
            'token_savings': pattern.features.get('insights', {}).get('token_efficiency'),
            'source_pattern_id': pattern.pattern_id
        }

    def analyze_failure_trends(self, agent_profile, time_window_hours: int = 24) -> Dict:
        """
        Analyze failure patterns to identify trends and learning opportunities.
        
        Args:
            agent_profile: AgentProfile object
            time_window_hours: Look at failures in recent N hours
        
        Returns:
            Dict with: 'common_errors', 'repeat_offenders', 'unresolved_issues'
        """
        from datetime import datetime, timedelta
        
        cutoff_time = datetime.now() - timedelta(hours=time_window_hours)
        recent_failures = [p for p in agent_profile.failure_patterns 
                          if datetime.fromisoformat(p.learned_at) > cutoff_time]
        
        error_counts = {}
        for failure in recent_failures:
            error_type = failure.category
            error_counts[error_type] = error_counts.get(error_type, 0) + failure.frequency
        
        # Identify repeat offenders
        repeat_offenders = {et: count for et, count in error_counts.items() if count > 2}
        
        # Identify unresolved (no recovery strategy)
        unresolved = [p for p in recent_failures if p.recovery_strategy is None]
        
        return {
            'common_errors': sorted(error_counts.items(), key=lambda x: x[1], reverse=True),
            'repeat_offenders': repeat_offenders,
            'unresolved_issues': [p.category for p in unresolved],
            'total_recent_failures': len(recent_failures)
        }

    @staticmethod
    def _signature(obj: Any, max_length: int = 100) -> str:
        """Generate a consistent signature for an object (input/output)."""
        if obj is None:
            return 'null'
        
        try:
            if isinstance(obj, str):
                return f"str({len(obj)})"
            elif isinstance(obj, dict):
                return f"dict({len(obj)}:{','.join(obj.keys()[:3])})"
            elif isinstance(obj, list):
                return f"list({len(obj)})"
            elif isinstance(obj, (int, float, bool)):
                return type(obj).__name__
            else:
                return type(obj).__name__
        except:
            return 'unknown'

    @staticmethod
    def _infer_approach(task_result: Dict) -> str:
        """Infer the high-level approach used to solve task."""
        tools = task_result.get('tool_calls', [])
        
        if 'llm_reasoning' in str(tools):
            return 'llm_reasoning'
        elif 'search' in str(tools):
            return 'search_and_apply'
        elif 'iteration' in str(tools):
            return 'iterative_refinement'
        elif 'template' in str(tools):
            return 'template_based'
        else:
            return 'heuristic'

    @staticmethod
    def _build_feature_signature(task_type: str, input_signature: str, 
                                context: Dict = None, error_type: str = None, 
                                tools_used: List[str] = None) -> Dict:
        """Build consistent feature signature for pattern matching."""
        sig = {
            'task_type': task_type,
            'input_signature': input_signature,
            'context_hash': hash(json.dumps(context or {}, sort_keys=True, default=str)) % (10 ** 8)
        }
        
        if error_type:
            sig['error_type'] = error_type
        
        if tools_used:
            sig['tools_hash'] = hash(tuple(sorted(tools_used))) % (10 ** 8)
        
        return sig


# Global singleton
_pattern_extractor_instance: Optional[PatternExtractor] = None


def get_pattern_extractor() -> PatternExtractor:
    """Get or create global PatternExtractor instance."""
    global _pattern_extractor_instance
    if _pattern_extractor_instance is None:
        _pattern_extractor_instance = PatternExtractor()
    return _pattern_extractor_instance
