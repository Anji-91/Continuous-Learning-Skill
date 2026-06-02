from neo4j import AsyncGraphDatabase
import logging

logger = logging.getLogger("cos.memory.temporal")

class TemporalGraph:
    """
    Interfaces with Neo4j to store and query the temporal and relational
    context of the system (workflows, agents, states, and causality).
    """
    def __init__(self, uri="bolt://localhost:7687", user="neo4j", password="cos_neo4j_pass"):
        self.uri = uri
        self.user = user
        self.password = password
        self.driver = None

    async def connect(self):
        self.driver = AsyncGraphDatabase.driver(self.uri, auth=(self.user, self.password))
        logger.info("Connected to Neo4j Temporal Graph.")

    async def close(self):
        if self.driver:
            await self.driver.close()

    async def record_event(self, agent_id: str, task_id: str, event_type: str):
        """
        Record a causal relationship in the graph.
        e.g., (Agent)-[:EXECUTED]->(Task)
        """
        query = """
        MERGE (a:Agent {id: $agent_id})
        MERGE (t:Task {id: $task_id})
        MERGE (a)-[r:PERFORMED {type: $event_type, timestamp: timestamp()}]->(t)
        RETURN r
        """
        async with self.driver.session() as session:
            result = await session.run(query, agent_id=agent_id, task_id=task_id, event_type=event_type)
            return await result.single()

# Singleton instance
temporal_graph = TemporalGraph()
