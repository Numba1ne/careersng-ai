"""
RAG Retriever - Query ChromaDB for relevant chunks
"""
import os
import logging
from pathlib import Path
import chromadb
from chromadb.config import Settings
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


class CareersNGRetriever:
    """
    Retrieve relevant chunks from ChromaDB based on user queries
    """
    
    def __init__(self, db_path=None, collection_name='careersng_v1'):
        self.db_path = Path(db_path) if db_path else Path(__file__).parent.parent / 'data' / 'chroma_db'
        self.collection_name = collection_name
        
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=str(self.db_path),
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Get collection
        try:
            self.collection = self.client.get_collection(name=self.collection_name)
            logger.info(f"Connected to ChromaDB collection: {self.collection_name}")
        except Exception as e:
            logger.error(f"Failed to connect to ChromaDB collection: {e}")
            raise
    
    def query(
        self,
        query_text: str,
        k: int = 6,
        category: Optional[str] = None,
        **kwargs
    ) -> List[Dict]:
        """
        Query ChromaDB for relevant chunks
        
        Args:
            query_text: User query string
            k: Number of results to return (default: 6)
            category: Optional category filter
            **kwargs: Additional ChromaDB query parameters
        
        Returns:
            List of dictionaries with 'text', 'source_url', 'title', 'score', etc.
        """
        # Build where clause for metadata filtering
        where = {}
        if category:
            where['category'] = category
        
        try:
            # Query ChromaDB
            results = self.collection.query(
                query_texts=[query_text],
                n_results=k,
                where=where if where else None,
                **kwargs
            )
            
            # Format results
            formatted_results = []
            if results['ids'] and len(results['ids'][0]) > 0:
                for i in range(len(results['ids'][0])):
                    result = {
                        'text': results['documents'][0][i],
                        'source_url': results['metadatas'][0][i].get('source_url', ''),
                        'title': results['metadatas'][0][i].get('title', ''),
                        'category': results['metadatas'][0][i].get('category', ''),
                        'thread_title': results['metadatas'][0][i].get('thread_title', ''),
                        'post_date': results['metadatas'][0][i].get('post_date', ''),
                        'score': 1.0 - results['distances'][0][i] if 'distances' in results else None,
                        'chunk_id': results['ids'][0][i],
                    }
                    formatted_results.append(result)
            
            logger.debug(f"Retrieved {len(formatted_results)} chunks for query: {query_text[:50]}...")
            return formatted_results
        
        except Exception as e:
            logger.error(f"Error querying ChromaDB: {e}")
            return []
    
    def get_categories(self) -> List[str]:
        """
        Get list of all unique categories in the index
        
        Returns:
            List of category names
        """
        try:
            all_data = self.collection.get()
            categories = set()
            for metadata in all_data['metadatas']:
                cat = metadata.get('category')
                if cat:
                    categories.add(cat)
            return sorted(list(categories))
        except Exception as e:
            logger.error(f"Error getting categories: {e}")
            return []


def create_retriever(db_path=None, collection_name='careersng_v1'):
    """
    Factory function to create a retriever instance
    """
    return CareersNGRetriever(db_path, collection_name)
