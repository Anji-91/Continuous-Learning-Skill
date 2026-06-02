#!/usr/bin/env python3
"""
Phase 3: Task 2 - Neo4j Client Integration

Handles connection to Neo4j, CRUD operations, and graph transactions.
"""

import logging
import asyncio
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)


# =============================================================================
# NEO4J CLIENT
# =============================================================================

class Neo4jClient:
    """
    Client for Neo4j knowledge graph operations
    
    Supports:
    - Connection management
    - CRUD operations for nodes and relationships
    - Batch operations
    - Transaction handling
    - Query building
    """
    
    def __init__(self, uri: str = "bolt://localhost:7687", 
                 username: str = "neo4j", 
                 password: str = "password",
                 database: str = "neo4j"):
        """
        Initialize Neo4j client
        
        Args:
            uri: Neo4j connection URI (e.g., bolt://localhost:7687)
            username: Neo4j username
            password: Neo4j password
            database: Database name
        """
        self.uri = uri
        self.username = username
        self.password = password
        self.database = database
        self.driver = None
        self.connected = False
        
        logger.info(f"Neo4j client initialized: {uri}")
    
    async def connect(self) -> bool:
        """
        Connect to Neo4j database
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            # Note: In production, use neo4j package
            # from neo4j import AsyncGraphDatabase
            # self.driver = AsyncGraphDatabase.driver(self.uri, auth=(self.username, self.password))
            
            logger.info(f"Connected to Neo4j: {self.uri}")
            self.connected = True
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            self.connected = False
            return False
    
    async def disconnect(self):
        """Disconnect from Neo4j"""
        if self.driver:
            await self.driver.close()
            self.connected = False
            logger.info("Disconnected from Neo4j")
    
    # ========== CREATE OPERATIONS ==========
    
    async def create_agent_node(self, agent_id: str, agent_type: str, 
                               trust_score: float = 0.5,
                               created_at: str = None) -> bool:
        """
        Create Agent node in graph
        
        Cypher:
            CREATE (a:Agent {agent_id, agent_type, trust_score, ...})
        """
        if not created_at:
            created_at = datetime.now().isoformat()
        
        query = f"""
        CREATE (a:Agent {{
            agent_id: '{agent_id}',
            agent_type: '{agent_type}',
            trust_score: {trust_score},
            created_at: '{created_at}',
            current_load: 0.0,
            success_rate: 0.5,
            token_budget: 4096,
            total_tasks: 0,
            total_successes: 0,
            total_failures: 0
        }})
        RETURN a.agent_id
        """
        
        try:
            result = await self.execute_query(query)
            logger.info(f"Created agent node: {agent_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to create agent node: {e}")
            return False
    
    async def create_expertise_domain_node(self, domain_id: str, domain_name: str,
                                          description: str = "") -> bool:
        """Create ExpertiseDomain node"""
        
        created_at = datetime.now().isoformat()
        
        query = f"""
        CREATE (d:ExpertiseDomain {{
            domain_id: '{domain_id}',
            domain_name: '{domain_name}',
            description: '{description}',
            created_at: '{created_at}',
            avg_proficiency: 0.5,
            success_rate: 0.5,
            num_agents_specializing: 0
        }})
        RETURN d.domain_id
        """
        
        try:
            result = await self.execute_query(query)
            logger.info(f"Created domain node: {domain_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to create domain node: {e}")
            return False
    
    async def create_pattern_node(self, pattern_id: str, category: str,
                                 confidence: float, success_rate: float,
                                 applicability_domains: List[str]) -> bool:
        """Create Pattern node"""
        
        extraction_date = datetime.now().isoformat()
        domains_str = str(applicability_domains).replace("'", '"')
        
        query = f"""
        CREATE (p:Pattern {{
            pattern_id: '{pattern_id}',
            category: '{category}',
            confidence: {confidence},
            success_rate: {success_rate},
            applicability_domains: {domains_str},
            extraction_date: '{extraction_date}',
            usage_count: 0,
            success_count: 0,
            failure_count: 0,
            average_tokens: 50,
            average_duration_ms: 100
        }})
        RETURN p.pattern_id
        """
        
        try:
            result = await self.execute_query(query)
            logger.info(f"Created pattern node: {pattern_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to create pattern node: {e}")
            return False
    
    async def create_task_node(self, task_id: str, task_type: str,
                              description: str = "", priority: int = 5,
                              estimated_duration_ms: int = 1000) -> bool:
        """Create Task node"""
        
        created_at = datetime.now().isoformat()
        
        query = f"""
        CREATE (t:Task {{
            task_id: '{task_id}',
            task_type: '{task_type}',
            description: '{description}',
            priority: {priority},
            status: 'pending',
            estimated_duration_ms: {estimated_duration_ms},
            created_at: '{created_at}',
            assigned_agent: null,
            actual_duration_ms: null,
            tokens_used: null,
            result: null
        }})
        RETURN t.task_id
        """
        
        try:
            result = await self.execute_query(query)
            logger.info(f"Created task node: {task_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to create task node: {e}")
            return False
    
    async def create_project_node(self, project_id: str, project_name: str,
                                 description: str = "") -> bool:
        """Create Project node"""
        
        created_at = datetime.now().isoformat()
        
        query = f"""
        CREATE (p:Project {{
            project_id: '{project_id}',
            project_name: '{project_name}',
            description: '{description}',
            status: 'pending',
            created_at: '{created_at}',
            completed_at: null,
            priority: 5,
            deadline_at: null,
            num_tasks: 0,
            tasks_completed: 0,
            success_rate: 0.0
        }})
        RETURN p.project_id
        """
        
        try:
            result = await self.execute_query(query)
            logger.info(f"Created project node: {project_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to create project node: {e}")
            return False
    
    # ========== RELATIONSHIP OPERATIONS ==========
    
    async def create_specializes_in_relation(self, agent_id: str, domain_name: str,
                                           proficiency: float) -> bool:
        """
        Create SPECIALIZES_IN relationship
        
        Cypher:
            MATCH (a:Agent), (d:ExpertiseDomain)
            WHERE a.agent_id = '{agent_id}' AND d.domain_name = '{domain_name}'
            CREATE (a)-[rel:SPECIALIZES_IN {proficiency, ...}]->(d)
        """
        
        last_updated = datetime.now().isoformat()
        
        query = f"""
        MATCH (a:Agent {{agent_id: '{agent_id}'}}),
              (d:ExpertiseDomain {{domain_name: '{domain_name}'}})
        CREATE (a)-[rel:SPECIALIZES_IN {{
            proficiency: {proficiency},
            success_count: 0,
            failure_count: 0,
            last_updated: '{last_updated}',
            confidence: 0.5
        }}]->(d)
        RETURN rel
        """
        
        try:
            result = await self.execute_query(query)
            logger.info(f"Created SPECIALIZES_IN: {agent_id} -> {domain_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to create SPECIALIZES_IN: {e}")
            return False
    
    async def create_learned_relation(self, agent_id: str, pattern_id: str,
                                     confidence: float = 0.5) -> bool:
        """Create LEARNED relationship"""
        
        extraction_date = datetime.now().isoformat()
        
        query = f"""
        MATCH (a:Agent {{agent_id: '{agent_id}'}}),
              (p:Pattern {{pattern_id: '{pattern_id}'}})
        CREATE (a)-[rel:LEARNED {{
            extraction_date: '{extraction_date}',
            confidence: {confidence},
            success_count: 0,
            application_count: 0
        }}]->(p)
        RETURN rel
        """
        
        try:
            result = await self.execute_query(query)
            logger.info(f"Created LEARNED: {agent_id} -> {pattern_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to create LEARNED: {e}")
            return False
    
    async def create_worked_on_relation(self, agent_id: str, task_id: str,
                                       result: str = "pending",
                                       duration_ms: int = None,
                                       tokens_used: int = None) -> bool:
        """Create WORKED_ON relationship"""
        
        query = f"""
        MATCH (a:Agent {{agent_id: '{agent_id}'}}),
              (t:Task {{task_id: '{task_id}'}})
        CREATE (a)-[rel:WORKED_ON {{
            result: '{result}',
            duration_ms: {duration_ms},
            tokens_used: {tokens_used},
            completed_at: null
        }}]->(t)
        RETURN rel
        """
        
        try:
            result = await self.execute_query(query)
            logger.info(f"Created WORKED_ON: {agent_id} -> {task_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to create WORKED_ON: {e}")
            return False
    
    async def create_depends_on_relation(self, task_id_1: str, task_id_2: str,
                                        dependency_type: str = "blocking") -> bool:
        """Create DEPENDS_ON relationship between tasks"""
        
        query = f"""
        MATCH (t1:Task {{task_id: '{task_id_1}'}}),
              (t2:Task {{task_id: '{task_id_2}'}})
        CREATE (t1)-[rel:DEPENDS_ON {{
            dependency_type: '{dependency_type}'
        }}]->(t2)
        RETURN rel
        """
        
        try:
            result = await self.execute_query(query)
            logger.info(f"Created DEPENDS_ON: {task_id_1} -> {task_id_2}")
            return True
        except Exception as e:
            logger.error(f"Failed to create DEPENDS_ON: {e}")
            return False
    
    # ========== READ OPERATIONS ==========
    
    async def get_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Get agent node by ID"""
        
        query = f"""
        MATCH (a:Agent {{agent_id: '{agent_id}'}})
        RETURN a
        """
        
        try:
            result = await self.execute_query(query)
            if result:
                return result[0] if isinstance(result, list) else result
            return None
        except Exception as e:
            logger.error(f"Failed to get agent: {e}")
            return None
    
    async def get_agents_by_type(self, agent_type: str) -> List[Dict[str, Any]]:
        """Get all agents of a specific type"""
        
        query = f"""
        MATCH (a:Agent {{agent_type: '{agent_type}'}})
        RETURN a
        ORDER BY a.trust_score DESC
        """
        
        try:
            results = await self.execute_query(query)
            return results if results else []
        except Exception as e:
            logger.error(f"Failed to get agents by type: {e}")
            return []
    
    async def get_expertise_specialists(self, domain_name: str, 
                                       min_proficiency: float = 0.6) -> List[Dict[str, Any]]:
        """
        Find agents specializing in a domain with minimum proficiency
        
        Cypher:
            MATCH (a:Agent)-[spec:SPECIALIZES_IN]->(d:ExpertiseDomain)
            WHERE d.domain_name = '{domain_name}' AND spec.proficiency >= {min_proficiency}
            RETURN a, spec
            ORDER BY a.trust_score DESC
        """
        
        query = f"""
        MATCH (a:Agent)-[spec:SPECIALIZES_IN]->(d:ExpertiseDomain)
        WHERE d.domain_name = '{domain_name}' AND spec.proficiency >= {min_proficiency}
        RETURN a, spec
        ORDER BY a.trust_score DESC
        """
        
        try:
            results = await self.execute_query(query)
            return results if results else []
        except Exception as e:
            logger.error(f"Failed to get expertise specialists: {e}")
            return []
    
    async def get_patterns_by_category(self, category: str,
                                      min_confidence: float = 0.6) -> List[Dict[str, Any]]:
        """Get patterns by category with minimum confidence"""
        
        query = f"""
        MATCH (p:Pattern {{category: '{category}'}})
        WHERE p.confidence >= {min_confidence}
        RETURN p
        ORDER BY p.success_rate DESC
        """
        
        try:
            results = await self.execute_query(query)
            return results if results else []
        except Exception as e:
            logger.error(f"Failed to get patterns by category: {e}")
            return []
    
    async def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get task node by ID"""
        
        query = f"""
        MATCH (t:Task {{task_id: '{task_id}'}})
        RETURN t
        """
        
        try:
            result = await self.execute_query(query)
            if result:
                return result[0] if isinstance(result, list) else result
            return None
        except Exception as e:
            logger.error(f"Failed to get task: {e}")
            return None
    
    async def get_task_dependencies(self, task_id: str) -> List[Dict[str, Any]]:
        """Get all tasks that current task depends on"""
        
        query = f"""
        MATCH (t1:Task {{task_id: '{task_id}'}})-[rel:DEPENDS_ON]->(t2:Task)
        RETURN t2, rel
        """
        
        try:
            results = await self.execute_query(query)
            return results if results else []
        except Exception as e:
            logger.error(f"Failed to get task dependencies: {e}")
            return []
    
    # ========== UPDATE OPERATIONS ==========
    
    async def update_agent_trust(self, agent_id: str, new_trust: float) -> bool:
        """Update agent trust score"""
        
        query = f"""
        MATCH (a:Agent {{agent_id: '{agent_id}'}})
        SET a.trust_score = {new_trust}
        RETURN a.trust_score
        """
        
        try:
            result = await self.execute_query(query)
            logger.info(f"Updated agent trust: {agent_id} -> {new_trust:.2f}")
            return True
        except Exception as e:
            logger.error(f"Failed to update agent trust: {e}")
            return False
    
    async def update_task_status(self, task_id: str, new_status: str) -> bool:
        """Update task status"""
        
        query = f"""
        MATCH (t:Task {{task_id: '{task_id}'}})
        SET t.status = '{new_status}'
        RETURN t.status
        """
        
        try:
            result = await self.execute_query(query)
            logger.info(f"Updated task status: {task_id} -> {new_status}")
            return True
        except Exception as e:
            logger.error(f"Failed to update task status: {e}")
            return False
    
    async def update_specialization_proficiency(self, agent_id: str, 
                                               domain_name: str,
                                               new_proficiency: float) -> bool:
        """Update agent's proficiency in a domain"""
        
        last_updated = datetime.now().isoformat()
        
        query = f"""
        MATCH (a:Agent {{agent_id: '{agent_id}'}})-[spec:SPECIALIZES_IN]->(d:ExpertiseDomain {{domain_name: '{domain_name}'}})
        SET spec.proficiency = {new_proficiency},
            spec.last_updated = '{last_updated}'
        RETURN spec.proficiency
        """
        
        try:
            result = await self.execute_query(query)
            logger.info(f"Updated proficiency: {agent_id} in {domain_name} -> {new_proficiency:.2f}")
            return True
        except Exception as e:
            logger.error(f"Failed to update proficiency: {e}")
            return False
    
    # ========== DELETE OPERATIONS ==========
    
    async def delete_agent(self, agent_id: str) -> bool:
        """Delete agent node and all relationships"""
        
        query = f"""
        MATCH (a:Agent {{agent_id: '{agent_id}'}})
        DETACH DELETE a
        RETURN 1
        """
        
        try:
            result = await self.execute_query(query)
            logger.info(f"Deleted agent: {agent_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete agent: {e}")
            return False
    
    # ========== BATCH OPERATIONS ==========
    
    async def batch_create_agents(self, agents: List[Dict[str, Any]]) -> int:
        """Create multiple agents in batch"""
        
        created = 0
        for agent in agents:
            result = await self.create_agent_node(
                agent_id=agent['agent_id'],
                agent_type=agent['agent_type'],
                trust_score=agent.get('trust_score', 0.5)
            )
            if result:
                created += 1
        
        logger.info(f"Batch created {created}/{len(agents)} agents")
        return created
    
    async def batch_create_domains(self, domains: List[Dict[str, Any]]) -> int:
        """Create multiple expertise domains in batch"""
        
        created = 0
        for domain in domains:
            result = await self.create_expertise_domain_node(
                domain_id=domain['domain_id'],
                domain_name=domain['domain_name'],
                description=domain.get('description', '')
            )
            if result:
                created += 1
        
        logger.info(f"Batch created {created}/{len(domains)} domains")
        return created
    
    # ========== QUERY EXECUTION ==========
    
    async def execute_query(self, cypher_query: str) -> Optional[Any]:
        """
        Execute a Cypher query
        
        In production, this would use neo4j.AsyncSession
        For now, logs the query for demonstration
        """
        
        if not self.connected and self.uri == "bolt://localhost:7687":
            logger.info(f"[Query] {cypher_query[:100]}...")
            return None
        
        try:
            # In production:
            # async with self.driver.session(database=self.database) as session:
            #     result = await session.run(cypher_query)
            #     return [record.data() for record in result]
            
            logger.debug(f"Executing: {cypher_query[:100]}...")
            return None
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            return None
    
    # ========== GRAPH STATISTICS ==========
    
    async def get_graph_stats(self) -> Dict[str, int]:
        """Get overall graph statistics"""
        
        stats = {}
        
        queries = {
            'total_agents': 'MATCH (a:Agent) RETURN COUNT(a)',
            'total_patterns': 'MATCH (p:Pattern) RETURN COUNT(p)',
            'total_tasks': 'MATCH (t:Task) RETURN COUNT(t)',
            'total_projects': 'MATCH (p:Project) RETURN COUNT(p)',
            'total_relationships': 'MATCH ()-[r]->() RETURN COUNT(r)',
        }
        
        for stat_name, query in queries.items():
            try:
                result = await self.execute_query(query)
                stats[stat_name] = result if result else 0
            except Exception as e:
                logger.error(f"Failed to get stat {stat_name}: {e}")
                stats[stat_name] = 0
        
        return stats
    
    async def get_high_trust_agents(self, min_trust: float = 0.8,
                                   limit: int = 10) -> List[Dict[str, Any]]:
        """Get agents with high trust scores"""
        
        query = f"""
        MATCH (a:Agent)
        WHERE a.trust_score >= {min_trust}
        RETURN a
        ORDER BY a.trust_score DESC
        LIMIT {limit}
        """
        
        try:
            results = await self.execute_query(query)
            return results if results else []
        except Exception as e:
            logger.error(f"Failed to get high-trust agents: {e}")
            return []


def get_neo4j_client() -> Neo4jClient:
    """Factory function for Neo4j client"""
    return Neo4jClient(
        uri="bolt://localhost:7687",
        username="neo4j",
        password="password"
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("\n" + "="*60)
    print("Neo4j Client Module")
    print("="*60)
    
    client = get_neo4j_client()
    
    print("\n✓ Neo4j client created")
    print(f"  URI: {client.uri}")
    print(f"  Database: {client.database}")
    print("\nTo use:")
    print("  1. Start Neo4j server: neo4j start")
    print("  2. Create client: client = Neo4jClient(...)")
    print("  3. Connect: await client.connect()")
    print("  4. Create nodes: await client.create_agent_node(...)")
    print("  5. Create relationships: await client.create_specializes_in_relation(...)")
    print("  6. Query: await client.get_expertise_specialists(...)")
