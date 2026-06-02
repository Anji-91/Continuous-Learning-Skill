import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any
import logging

logger = logging.getLogger("cos.memory.semantic")

class SemanticMemory:
    """
    Interfaces with ChromaDB for embedding and retrieving high-dimensional
    context such as code snippets, documentation, and agent reasoning traces.
    """
    def __init__(self, host="localhost", port=8000):
        try:
            self.client = chromadb.HttpClient(host=host, port=port, settings=Settings(allow_reset=True))
            self.collection = self.client.get_or_create_collection(name="cos_cognitive_context")
            logger.info("Connected to ChromaDB Semantic Memory.")
        except Exception as e:
            logger.error(f"Failed to connect to ChromaDB: {e}")
            self.client = None
            self.collection = None

    def store_memory(self, doc_id: str, text: str, metadata: Dict[str, Any] = None):
        if not self.collection:
            return False
        
        self.collection.add(
            documents=[text],
            metadatas=[metadata or {}],
            ids=[doc_id]
        )
        logger.debug(f"Stored semantic memory: {doc_id}")
        return True

    def retrieve_context(self, query: str, n_results: int = 3) -> List[Dict[str, Any]]:
        """
        Retrieves the most semantically relevant memories to augment agent context.
        """
        if not self.collection:
            return []
            
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results
        )
        
        # Format the output
        context = []
        if results and results['documents']:
            for i in range(len(results['documents'][0])):
                context.append({
                    "id": results['ids'][0][i],
                    "document": results['documents'][0][i],
                    "metadata": results['metadatas'][0][i] if results['metadatas'] else {}
                })
        return context

semantic_store = SemanticMemory()
