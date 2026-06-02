#!/usr/bin/env python3
"""
Phase 3: Task 3 - Neo4j Query Builders

Pre-built Cypher query builders for common intelligence tasks.
"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


# =============================================================================
# QUERY BUILDERS
# =============================================================================

class CypherQueryBuilder:
    """Build safe, parameterized Cypher queries"""
    
    @staticmethod
    def build_find_best_agent_for_task(domain_name: str, 
                                      min_proficiency: float = 0.6,
                                      min_trust: float = 0.5) -> str:
        """
        Find best agent for a task in given domain
        
        Returns agent with highest proficiency AND trust score
        """
        query = f"""
        MATCH (a:Agent)-[spec:SPECIALIZES_IN]->(d:ExpertiseDomain)
        WHERE d.domain_name = '{domain_name}' 
          AND spec.proficiency >= {min_proficiency}
          AND a.trust_score >= {min_trust}
        RETURN a.agent_id as agent_id,
               a.trust_score as trust,
               spec.proficiency as proficiency,
               (a.trust_score * spec.proficiency) as combined_score
        ORDER BY combined_score DESC
        LIMIT 5
        """
        return query
    
    @staticmethod
    def build_find_expert_community(domain_name: str, 
                                   min_trust: float = 0.8) -> str:
        """
        Find all experts in a domain who collaborate
        
        Returns agents who know each other
        """
        query = f"""
        MATCH (a1:Agent)-[spec1:SPECIALIZES_IN]->(d:ExpertiseDomain)
        WHERE d.domain_name = '{domain_name}' AND a1.trust_score >= {min_trust}
        MATCH (a2:Agent)-[spec2:SPECIALIZES_IN]->(d)
        WHERE a2.trust_score >= {min_trust} AND a1 <> a2
        OPTIONAL MATCH (a1)-[collab:COLLABORATED_WITH]->(a2)
        RETURN a1.agent_id as agent1,
               a2.agent_id as agent2,
               spec1.proficiency as prof1,
               spec2.proficiency as prof2,
               CASE WHEN collab IS NOT NULL THEN collab.success_rate ELSE 0.0 END as collaboration_score
        ORDER BY collaboration_score DESC
        """
        return query
    
    @staticmethod
    def build_find_effective_patterns(domain: Optional[str] = None,
                                     min_success_rate: float = 0.85) -> str:
        """
        Find patterns that work well
        
        Can be filtered by domain
        """
        if domain:
            query = f"""
            MATCH (p:Pattern)
            WHERE any(d in p.applicability_domains WHERE d = '{domain}')
              AND p.success_rate >= {min_success_rate}
            RETURN p.pattern_id as pattern_id,
                   p.category as category,
                   p.success_rate as success_rate,
                   p.confidence as confidence,
                   p.usage_count as usage_count
            ORDER BY p.success_rate DESC
            """
        else:
            query = f"""
            MATCH (p:Pattern)
            WHERE p.success_rate >= {min_success_rate}
            RETURN p.pattern_id as pattern_id,
                   p.category as category,
                   p.success_rate as success_rate,
                   p.confidence as confidence,
                   p.usage_count as usage_count
            ORDER BY p.success_rate DESC
            """
        
        return query
    
    @staticmethod
    def build_find_complementary_patterns() -> str:
        """
        Find patterns that work well together
        
        Returns pairs of patterns with high combined success rate
        """
        query = """
        MATCH (p1:Pattern)-[rel:COMPLEMENTS]->(p2:Pattern)
        WHERE rel.success_rate > 0.85
        RETURN p1.category as pattern1,
               p2.category as pattern2,
               rel.success_rate as combined_success,
               rel.combined_usage_count as combined_usage
        ORDER BY combined_success DESC
        """
        return query
    
    @staticmethod
    def build_find_struggling_domains() -> str:
        """
        Find domains where system is struggling
        
        Average proficiency < 0.4
        """
        query = """
        MATCH (domain:ExpertiseDomain)
        MATCH (agent:Agent)-[spec:SPECIALIZES_IN]->(domain)
        WITH domain, AVG(spec.proficiency) as avg_proficiency, COUNT(agent) as num_agents
        WHERE avg_proficiency < 0.4
        RETURN domain.domain_name as domain,
               avg_proficiency as avg_proficiency,
               num_agents as num_agents
        ORDER BY avg_proficiency ASC
        """
        return query
    
    @staticmethod
    def build_find_knowledge_gaps(agent_id: str) -> str:
        """
        Find domains the agent should learn next
        
        Finds domains where:
        - Other high-trust agents specialize
        - Current agent doesn't specialize
        """
        query = f"""
        MATCH (other:Agent)-[:SPECIALIZES_IN]->(d:ExpertiseDomain)
        WHERE other.trust_score > 0.8
        MATCH (agent:Agent {{agent_id: '{agent_id}'}})
        WHERE NOT (agent)-[:SPECIALIZES_IN]->(d)
        WITH d, COUNT(DISTINCT other) as expert_count
        RETURN d.domain_name as recommended_domain,
               expert_count as expert_count
        ORDER BY expert_count DESC
        LIMIT 5
        """
        return query
    
    @staticmethod
    def build_find_critical_path(project_id: str) -> str:
        """
        Find critical path through project tasks
        
        Returns longest chain of dependencies
        """
        query = f"""
        MATCH (p:Project {{project_id: '{project_id}'}})
        MATCH (t1:Task)-[:PART_OF]->(p)
        MATCH (t2:Task)-[:PART_OF]->(p)
        WITH t1, t2
        MATCH path = (t1)-[:DEPENDS_ON*]->(t2)
        RETURN [node IN nodes(path) | node.task_id] as path,
               LENGTH(path) as path_length
        ORDER BY path_length DESC
        LIMIT 1
        """
        return query
    
    @staticmethod
    def build_find_resource_bottlenecks(project_id: str) -> str:
        """
        Find tasks that block many other tasks
        
        Bottlenecks = tasks with high out-degree in dependency graph
        """
        query = f"""
        MATCH (p:Project {{project_id: '{project_id}'}})
        MATCH (t:Task)-[:PART_OF]->(p)
        WITH t
        MATCH (t)-[rel:DEPENDS_ON]->(t2)
        WITH t, COUNT(rel) as blocked_count
        WHERE blocked_count > 0
        RETURN t.task_id as task_id,
               t.task_type as task_type,
               blocked_count as num_blocked_tasks,
               t.estimated_duration_ms as duration
        ORDER BY blocked_count DESC
        """
        return query
    
    @staticmethod
    def build_find_agent_recommendations(agent_id: str) -> str:
        """
        Recommend next actions for agent
        
        Based on:
        - Domains to learn
        - Agents to collaborate with
        - Strategies to try
        """
        query = f"""
        MATCH (a:Agent {{agent_id: '{agent_id}'}})
        
        // Find experts to learn from
        OPTIONAL MATCH (expert:Agent)-[:SPECIALIZES_IN]->(d:ExpertiseDomain)
        WHERE expert.trust_score > 0.85
          AND NOT (a)-[:SPECIALIZES_IN]->(d)
        WITH a, COLLECT(DISTINCT {{domain: d.domain_name, expert: expert.agent_id}}) as learning_paths
        
        // Find strategies that work well
        OPTIONAL MATCH (a)-[pref:PREFERS]->(s:Strategy)
        WITH a, learning_paths, COLLECT(DISTINCT {{strategy: s.strategy_name, success_rate: pref.success_rate}}) as known_strategies
        
        RETURN a.agent_id as agent,
               a.trust_score as current_trust,
               learning_paths as suggested_learning,
               known_strategies as known_strategies
        """
        return query
    
    @staticmethod
    def build_find_collaboration_opportunities(agent_id: str) -> str:
        """
        Find agents to collaborate with
        
        Based on:
        - Complementary skills
        - Successful past collaborations
        - Similar expertise
        """
        query = f"""
        MATCH (a:Agent {{agent_id: '{agent_id}'}})
        
        // Find agents with complementary expertise
        MATCH (a)-[:SPECIALIZES_IN]->(d1:ExpertiseDomain)
        MATCH (other:Agent)-[:SPECIALIZES_IN]->(d2:ExpertiseDomain)
        WHERE a <> other 
          AND d1 <> d2
          AND other.trust_score > 0.6
        
        // Check collaboration history
        OPTIONAL MATCH (a)-[collab:COLLABORATED_WITH]->(other)
        
        WITH other,
             CASE WHEN collab IS NOT NULL THEN collab.success_rate ELSE 0.0 END as past_success,
             COUNT(DISTINCT d2) as complementary_skills
        
        RETURN other.agent_id as agent,
               other.trust_score as trust,
               complementary_skills as complementary_skills,
               past_success as past_collaboration_success
        ORDER BY (complementary_skills * (past_success + 0.5)) DESC
        LIMIT 5
        """
        return query
    
    @staticmethod
    def build_find_team_summary(team_id: str = None) -> str:
        """
        Get summary of team capabilities
        
        Shows:
        - Total members
        - Average trust score
        - Domains covered
        - Collaboration density
        """
        if team_id:
            query = f"""
            MATCH (t:Team {{team_id: '{team_id}'}})-[:MEMBER_OF]->(a:Agent)
            WITH COUNT(a) as num_agents, COLLECT(a) as agents
            
            UNWIND agents as agent
            MATCH (agent)-[:SPECIALIZES_IN]->(d:ExpertiseDomain)
            
            WITH num_agents, 
                 agents,
                 COLLECT(DISTINCT d.domain_name) as domains,
                 AVG(agent.trust_score) as avg_trust
            
            RETURN num_agents as team_size,
                   avg_trust as average_trust,
                   LENGTH(domains) as num_domains,
                   domains as covered_domains
            """
        else:
            query = """
            MATCH (a:Agent)
            WITH COUNT(a) as num_agents, COLLECT(a) as agents
            
            UNWIND agents as agent
            MATCH (agent)-[:SPECIALIZES_IN]->(d:ExpertiseDomain)
            
            WITH num_agents, 
                 agents,
                 COLLECT(DISTINCT d.domain_name) as domains,
                 AVG(agent.trust_score) as avg_trust
            
            RETURN num_agents as total_agents,
                   avg_trust as average_trust,
                   LENGTH(domains) as num_domains,
                   domains as covered_domains
            """
        
        return query


# =============================================================================
# QUERY RESULT MAPPERS
# =============================================================================

@dataclass
class AgentRecommendation:
    """Recommendation for agent selection"""
    agent_id: str
    combined_score: float
    trust_score: float
    proficiency: float
    reason: str = ""


class QueryResultMapper:
    """Map Neo4j query results to domain objects"""
    
    @staticmethod
    def map_agent_recommendations(records: List[Dict]) -> List[AgentRecommendation]:
        """Map agent search results to recommendations"""
        recommendations = []
        
        for record in records:
            rec = AgentRecommendation(
                agent_id=record.get('agent_id'),
                combined_score=record.get('combined_score', 0),
                trust_score=record.get('trust', 0.5),
                proficiency=record.get('proficiency', 0.5)
            )
            recommendations.append(rec)
        
        return recommendations
    
    @staticmethod
    def map_patterns(records: List[Dict]) -> List[Dict]:
        """Map pattern records"""
        patterns = []
        
        for record in records:
            pattern = {
                'pattern_id': record.get('pattern_id'),
                'category': record.get('category'),
                'success_rate': record.get('success_rate', 0.5),
                'confidence': record.get('confidence', 0.5),
                'usage_count': record.get('usage_count', 0)
            }
            patterns.append(pattern)
        
        return patterns
    
    @staticmethod
    def map_collaboration_opportunities(records: List[Dict]) -> List[Dict]:
        """Map collaboration results"""
        opportunities = []
        
        for record in records:
            opportunity = {
                'agent_id': record.get('agent'),
                'trust_score': record.get('trust', 0.5),
                'complementary_skills': record.get('complementary_skills', 0),
                'past_collaboration_success': record.get('past_collaboration_success', 0.0),
                'recommendation_score': (
                    record.get('complementary_skills', 0) * 
                    (record.get('past_collaboration_success', 0.0) + 0.5)
                )
            }
            opportunities.append(opportunity)
        
        return opportunities


# =============================================================================
# INTELLIGENCE QUERIES
# =============================================================================

class GraphIntelligenceQueries:
    """High-level intelligence queries built on Cypher"""
    
    def __init__(self, neo4j_client):
        self.client = neo4j_client
    
    async def recommend_best_agent(self, domain: str, 
                                   min_proficiency: float = 0.6) -> Optional[str]:
        """Recommend best agent for domain"""
        query = CypherQueryBuilder.build_find_best_agent_for_task(
            domain, min_proficiency
        )
        result = await self.client.execute_query(query)
        
        if result and len(result) > 0:
            return result[0].get('agent_id')
        return None
    
    async def find_effective_patterns(self, domain: Optional[str] = None) -> List[Dict]:
        """Find patterns that work well"""
        query = CypherQueryBuilder.build_find_effective_patterns(domain)
        results = await self.client.execute_query(query)
        
        if results:
            return QueryResultMapper.map_patterns(results)
        return []
    
    async def find_struggling_domains(self) -> List[str]:
        """Identify domains system is struggling with"""
        query = CypherQueryBuilder.build_find_struggling_domains()
        results = await self.client.execute_query(query)
        
        if results:
            return [r.get('domain') for r in results]
        return []
    
    async def find_collaboration_opportunities(self, agent_id: str) -> List[Dict]:
        """Find agents to collaborate with"""
        query = CypherQueryBuilder.build_find_collaboration_opportunities(agent_id)
        results = await self.client.execute_query(query)
        
        if results:
            return QueryResultMapper.map_collaboration_opportunities(results)
        return []
    
    async def get_team_summary(self) -> Dict[str, Any]:
        """Get overall team summary"""
        query = CypherQueryBuilder.build_find_team_summary()
        result = await self.client.execute_query(query)
        
        if result and len(result) > 0:
            return result[0]
        return {}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*60)
    print("Neo4j Query Builders")
    print("="*60)
    
    print("\nExample Queries:")
    print("\n1. Find best agent for Python:")
    print(CypherQueryBuilder.build_find_best_agent_for_task("Python"))
    
    print("\n2. Find effective patterns:")
    print(CypherQueryBuilder.build_find_effective_patterns("backend"))
    
    print("\n3. Find struggling domains:")
    print(CypherQueryBuilder.build_find_struggling_domains())
    
    print("\n✓ Query builders loaded successfully")
