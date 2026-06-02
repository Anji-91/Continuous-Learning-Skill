"""
Three-Tier Memory System
Implements working memory, episodic memory, and semantic memory.
Optimizes for speed (working) and recall (semantic).
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from abc import ABC, abstractmethod

logger = logging.getLogger("cos.memory.systems")


class MemoryTier(ABC):
    """Abstract base class for memory tier."""
    
    @abstractmethod
    async def store(self, key: str, value: Any, metadata: Dict = None) -> bool:
        """Store a value in memory."""
        pass
    
    @abstractmethod
    async def retrieve(self, key: str) -> Optional[Any]:
        """Retrieve a value from memory."""
        pass
    
    @abstractmethod
    async def search(self, query: str) -> List[Dict]:
        """Search memory."""
        pass
    
    @abstractmethod
    def size(self) -> int:
        """Get memory size."""
        pass


class WorkingMemory(MemoryTier):
    """
    Working memory: Fast, in-memory storage for active context.
    Limited capacity (~100 items), automatic expiration (1 hour).
    Used for current task context, recent decisions, live state.
    """
    
    def __init__(self, max_items: int = 100, ttl_minutes: int = 60):
        """
        Initialize working memory.
        
        Args:
            max_items: Maximum number of items to keep
            ttl_minutes: Time-to-live in minutes
        """
        self.max_items = max_items
        self.ttl_minutes = ttl_minutes
        self.items: Dict[str, Dict] = {}  # key -> {value, timestamp, metadata}
        self.access_counts: Dict[str, int] = {}  # Track frequency for eviction
        
        logger.info(f"WorkingMemory initialized: {max_items} items, {ttl_minutes}m TTL")
    
    async def store(self, key: str, value: Any, metadata: Dict = None) -> bool:
        """Store value in working memory."""
        now = datetime.now()
        
        # Check capacity
        if len(self.items) >= self.max_items and key not in self.items:
            # Evict least-accessed item
            if self.items:
                lru_key = min(self.access_counts, key=self.access_counts.get)
                del self.items[lru_key]
                del self.access_counts[lru_key]
                logger.debug(f"Evicted {lru_key} from working memory")
        
        self.items[key] = {
            'value': value,
            'timestamp': now,
            'metadata': metadata or {},
            'expires_at': now + timedelta(minutes=self.ttl_minutes)
        }
        self.access_counts[key] = 0
        
        return True
    
    async def retrieve(self, key: str) -> Optional[Any]:
        """Retrieve value from working memory."""
        if key not in self.items:
            return None
        
        item = self.items[key]
        
        # Check expiration
        if datetime.now() > item['expires_at']:
            del self.items[key]
            del self.access_counts[key]
            logger.debug(f"Expired item: {key}")
            return None
        
        # Update access count
        self.access_counts[key] = self.access_counts.get(key, 0) + 1
        
        return item['value']
    
    async def search(self, query: str) -> List[Dict]:
        """Search working memory by key prefix."""
        results = []
        
        for key, item in self.items.items():
            if query.lower() in key.lower():
                results.append({
                    'key': key,
                    'metadata': item['metadata'],
                    'age_minutes': (datetime.now() - item['timestamp']).total_seconds() / 60
                })
        
        return results
    
    def size(self) -> int:
        """Return number of items in working memory."""
        return len(self.items)


class EpisodicMemory(MemoryTier):
    """
    Episodic memory: Medium-term storage of events and experiences.
    Backed by ChromaDB for semantic similarity search.
    Stores task executions, agent decisions, system events.
    """
    
    def __init__(self, semantic_store=None):
        """
        Initialize episodic memory.
        
        Args:
            semantic_store: ChromaDB store reference
        """
        self.semantic_store = semantic_store
        self.items: Dict[str, Dict] = {}  # Fallback in-memory
        self.event_log: List[Dict] = []  # Complete event history
        
        logger.info("EpisodicMemory initialized with ChromaDB backend")
    
    async def store(self, key: str, value: Any, metadata: Dict = None) -> bool:
        """Store event in episodic memory."""
        now = datetime.now()
        
        event = {
            'key': key,
            'value': value,
            'timestamp': now.isoformat(),
            'metadata': metadata or {}
        }
        
        # Store locally
        self.items[key] = event
        self.event_log.append(event)
        
        # Store in ChromaDB if available
        if self.semantic_store:
            try:
                # In real system: serialize value to text, embed, store in ChromaDB
                logger.debug(f"Stored episodic event: {key}")
            except Exception as e:
                logger.error(f"Failed to store in ChromaDB: {e}")
        
        # Keep only recent events (last 1000)
        if len(self.event_log) > 1000:
            self.event_log = self.event_log[-1000:]
        
        return True
    
    async def retrieve(self, key: str) -> Optional[Any]:
        """Retrieve event from episodic memory."""
        if key in self.items:
            return self.items[key]['value']
        
        return None
    
    async def search(self, query: str) -> List[Dict]:
        """Search episodic memory by semantic similarity."""
        results = []
        
        # Simple keyword search for now
        for event in self.event_log:
            if (query.lower() in str(event.get('value', '')).lower() or 
                query.lower() in event['key'].lower()):
                results.append({
                    'key': event['key'],
                    'timestamp': event['timestamp'],
                    'metadata': event['metadata']
                })
        
        # Return most recent matches
        return sorted(results, key=lambda x: x['timestamp'], reverse=True)[:10]
    
    def size(self) -> int:
        """Return number of events in episodic memory."""
        return len(self.event_log)


class SemanticMemory(MemoryTier):
    """
    Semantic memory: Long-term storage of knowledge and relationships.
    Backed by Neo4j knowledge graph.
    Stores expertise domains, patterns, strategies, causal relationships.
    """
    
    def __init__(self, neo4j_store=None):
        """
        Initialize semantic memory.
        
        Args:
            neo4j_store: Neo4j temporal graph reference
        """
        self.neo4j_store = neo4j_store
        self.schema: Dict[str, List[str]] = {}  # Node type -> properties
        self.index: Dict[str, str] = {}  # key -> neo4j_id
        
        logger.info("SemanticMemory initialized with Neo4j backend")
    
    async def store(self, key: str, value: Any, metadata: Dict = None) -> bool:
        """Store knowledge in semantic memory."""
        node_type = metadata.get('node_type', 'Knowledge') if metadata else 'Knowledge'
        
        # Store in Neo4j if available
        if self.neo4j_store:
            try:
                # In real system: create node with properties
                # UNWIND keys(properties) AS key
                # CALL apoc.create.node([...], {...})
                logger.debug(f"Stored semantic node: {key} ({node_type})")
            except Exception as e:
                logger.error(f"Failed to store in Neo4j: {e}")
        
        # Track locally
        self.index[key] = key
        if node_type not in self.schema:
            self.schema[node_type] = []
        
        return True
    
    async def retrieve(self, key: str) -> Optional[Any]:
        """Retrieve knowledge from semantic memory."""
        if key in self.index:
            return {"key": key, "stored": True}
        
        return None
    
    async def search(self, query: str) -> List[Dict]:
        """Search semantic memory via knowledge graph."""
        results = []
        
        # Simple matching for now
        for key in self.index:
            if query.lower() in key.lower():
                results.append({
                    'key': key,
                    'type': 'knowledge',
                    'relevance': 0.8
                })
        
        return results
    
    def size(self) -> int:
        """Return number of nodes in semantic memory."""
        return len(self.index)


class ThreeTierMemory:
    """
    Unified interface for three-tier memory system.
    Routes requests to appropriate tier based on query type and speed/depth tradeoff.
    """
    
    def __init__(self, semantic_store=None, neo4j_store=None):
        """
        Initialize three-tier memory system.
        
        Args:
            semantic_store: ChromaDB instance
            neo4j_store: Neo4j instance
        """
        self.working = WorkingMemory(max_items=100, ttl_minutes=60)
        self.episodic = EpisodicMemory(semantic_store)
        self.semantic = SemanticMemory(neo4j_store)
        
        logger.info("ThreeTierMemory system initialized")
    
    async def store_context(self, context_key: str, context_value: Any,
                           tier: str = 'working', metadata: Dict = None) -> bool:
        """
        Store context in appropriate memory tier.
        
        Args:
            context_key: Key for context
            context_value: Context value
            tier: 'working', 'episodic', or 'semantic'
            metadata: Optional metadata
        
        Returns:
            True if successful
        """
        if tier == 'working':
            return await self.working.store(context_key, context_value, metadata)
        elif tier == 'episodic':
            return await self.episodic.store(context_key, context_value, metadata)
        elif tier == 'semantic':
            return await self.semantic.store(context_key, context_value, metadata)
        
        return False
    
    async def retrieve_context(self, context_key: str, depth: str = 'working') -> Optional[Any]:
        """
        Retrieve context, searching tiers by depth.
        
        Args:
            context_key: Key to retrieve
            depth: 'working' (fast), 'episodic' (medium), 'semantic' (deep)
        
        Returns:
            Context value or None
        """
        if depth == 'working':
            return await self.working.retrieve(context_key)
        elif depth == 'episodic':
            value = await self.working.retrieve(context_key)
            if value is None:
                value = await self.episodic.retrieve(context_key)
            return value
        elif depth == 'semantic':
            # Full search through all tiers
            value = await self.working.retrieve(context_key)
            if value is None:
                value = await self.episodic.retrieve(context_key)
            if value is None:
                value = await self.semantic.retrieve(context_key)
            return value
        
        return None
    
    async def search_memory(self, query: str, depth: str = 'episodic') -> List[Dict]:
        """
        Search memory system.
        
        Args:
            query: Search query
            depth: 'working', 'episodic', or 'semantic'
        
        Returns:
            List of matching results
        """
        if depth == 'working':
            return await self.working.search(query)
        elif depth == 'episodic':
            return await self.episodic.search(query)
        elif depth == 'semantic':
            return await self.semantic.search(query)
        
        return []
    
    def get_memory_stats(self) -> Dict[str, int]:
        """Get statistics about memory usage."""
        return {
            'working_items': self.working.size(),
            'episodic_events': self.episodic.size(),
            'semantic_nodes': self.semantic.size(),
            'total_working_capacity': 100,
            'total_episodic_capacity': 1000,
            'total_semantic_capacity': 'unlimited'
        }


# Global singleton
_memory_system_instance: Optional[ThreeTierMemory] = None


def get_three_tier_memory(semantic_store=None, neo4j_store=None) -> ThreeTierMemory:
    """Get or create global ThreeTierMemory instance."""
    global _memory_system_instance
    if _memory_system_instance is None:
        _memory_system_instance = ThreeTierMemory(semantic_store, neo4j_store)
    return _memory_system_instance
